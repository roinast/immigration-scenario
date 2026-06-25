using System;
using System.Collections.Generic;
using ImmConnect.Plugins.Helpers;
using Microsoft.Xrm.Sdk;
using Microsoft.Xrm.Sdk.Query;

namespace ImmConnect.Plugins
{
    /// <summary>
    /// Trigger: imi_delegation — Pre-Create, Sync.
    /// Validates BRule-02 (caseload cap) and BRule-05 (specialisation; region advisory).
    /// Sets imi_isactive on the target entity in-place — never throws to block creation.
    /// Sends a rejection email to the sender when validation fails.
    /// </summary>
    public class DelegationValidationPlugin : PluginBase
    {
        protected override void Execute(
            IPluginExecutionContext context,
            IOrganizationService service,
            ITracingService tracer)
        {
            tracer.Trace("[DelegationValidation] Starting execution.");

            // STEP 1 — Read target entity
            var entity = context.InputParameters.Contains("Target")
                ? context.InputParameters["Target"] as Entity
                : null;

            if (entity == null)
            {
                tracer.Trace("[DelegationValidation] Target entity not present — exiting.");
                return;
            }

            var receiverRef = entity.Contains("imi_delegatedtouserid")
                ? entity["imi_delegatedtouserid"] as EntityReference
                : null;
            var senderRef = entity.Contains("imi_delegatedfromuserid")
                ? entity["imi_delegatedfromuserid"] as EntityReference
                : null;
            var caseRef = entity.Contains("imi_caseid")
                ? entity["imi_caseid"] as EntityReference
                : null;

            if (receiverRef == null || senderRef == null || caseRef == null)
            {
                tracer.Trace("[DelegationValidation] Required lookup(s) missing (receiver/sender/case) — exiting.");
                return;
            }

            var receiverId = receiverRef.Id;
            var senderId = senderRef.Id;

            // STEP 2 — Get receiver profile
            var receiver = service.Retrieve(
                "systemuser", receiverId,
                new ColumnSet("imi_maxcaseload", "imi_casetypespecialisation",
                              "imi_region", "internalemailaddress", "fullname"));

            // STEP 3 — Get case details
            var caseRecord = service.Retrieve(
                "incident", caseRef.Id,
                new ColumnSet("imi_casetype", "imi_region", "title"));

            // STEP 4 — Count receiver's active caseload
            var receiverLoad = OfficerHelper.GetActiveCaseload(service, receiverId);
            tracer.Trace($"[DelegationValidation] Receiver current caseload: {receiverLoad}.");

            // STEP 5 — Validation
            var validationPassed = true;
            var failureReasons = new List<string>();

            var caseTypeOsv = caseRecord.Contains("imi_casetype")
                ? caseRecord["imi_casetype"] as OptionSetValue
                : null;
            var caseType = caseTypeOsv != null ? caseTypeOsv.Value : 0;
            var caseTypeLabel = OfficerHelper.GetCaseTypeLabel(caseType);

            // CHECK A — Caseload cap (BRule-02)
            var maxCaseload = 0;
            if (receiver.Contains("imi_maxcaseload") && receiver["imi_maxcaseload"] != null)
                maxCaseload = (int)receiver["imi_maxcaseload"];

            if (maxCaseload > 0 && receiverLoad >= maxCaseload)
            {
                failureReasons.Add($"Receiver has reached maximum caseload ({receiverLoad}/{maxCaseload})");
                validationPassed = false;
            }

            // CHECK B — Case type specialisation (BRule-05)
            // IndexOf used instead of Contains(string, StringComparison) — not available on net462.
            var spec = receiver.Contains("imi_casetypespecialisation")
                ? receiver["imi_casetypespecialisation"] as string ?? ""
                : "";

            if (!string.IsNullOrEmpty(spec) &&
                spec.IndexOf(caseTypeLabel, StringComparison.OrdinalIgnoreCase) < 0)
            {
                failureReasons.Add($"Receiver is not specialised in {caseTypeLabel}");
                validationPassed = false;
            }

            // CHECK C — Region mismatch (advisory only, BRule-05)
            var receiverRegion = receiver.Contains("imi_region")
                ? receiver["imi_region"] as string ?? ""
                : "";
            var caseRegion = caseRecord.Contains("imi_region")
                ? caseRecord["imi_region"] as string ?? ""
                : "";

            if (!string.IsNullOrEmpty(receiverRegion) && receiverRegion != caseRegion)
            {
                tracer.Trace($"[DelegationValidation] Region mismatch advisory: receiver={receiverRegion}, case={caseRegion}");
            }

            // STEP 6 — Set result on target entity (Pre-Create: modifies record in-place, no service.Update)
            entity["imi_isactive"] = validationPassed;

            // STEP 7 — Send rejection email to sender when validation failed
            if (!validationPassed)
            {
                tracer.Trace($"[DelegationValidation] Validation failed: {string.Join("; ", failureReasons)}");

                var sender = service.Retrieve(
                    "systemuser", senderId,
                    new ColumnSet("internalemailaddress", "fullname"));

                var senderEmail = sender.Contains("internalemailaddress")
                    ? sender["internalemailaddress"] as string
                    : null;

                if (!string.IsNullOrEmpty(senderEmail))
                {
                    var caseTitle = caseRecord.Contains("title")
                        ? caseRecord["title"] as string ?? "(no title)"
                        : "(no title)";
                    var reasons = string.Join("\n", failureReasons);

                    var subject = "[DELEGATION REJECTED] Case delegation could not be processed";
                    var body =
                        $"Your delegation request for case {caseTitle} was rejected.\n\n" +
                        $"Reasons:\n{reasons}\n\n" +
                        "Please review and resubmit.";

                    EmailHelper.SendEmail(service, tracer, caseRef, new[] { senderEmail }, subject, body);
                }
                else
                {
                    tracer.Trace("[DelegationValidation] Sender has no email address — rejection email skipped.");
                }
            }

            tracer.Trace($"[DelegationValidation] Execution complete. Validation passed: {validationPassed}.");
        }
    }
}

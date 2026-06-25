using System;
using System.Collections.Generic;
using System.Linq;
using ImmConnect.Plugins.Helpers;
using Microsoft.Xrm.Sdk;
using Microsoft.Xrm.Sdk.Query;

namespace ImmConnect.Plugins
{
    /// <summary>
    /// Trigger: slakpiinstance — Post-Update, Async, filter on status.
    /// Handles SLA Warning (status=3) and Breach (status=4).
    /// On Breach: escalates the incident, adds to queue, creates an immutable
    /// escalation log, and emails team leads. On Warning: emails team leads only.
    /// </summary>
    public class SlaBreachPlugin : PluginBase
    {
        protected override void Execute(
            IPluginExecutionContext context,
            IOrganizationService service,
            ITracingService tracer)
        {
            tracer.Trace("[SlaBreachPlugin] Starting execution.");

            // STEP 1 — Read trigger output
            Entity entity;
            if (context.PostEntityImages.Contains("PostImage"))
            {
                entity = context.PostEntityImages["PostImage"];
            }
            else
            {
                tracer.Trace("[SlaBreachPlugin] PostImage not registered — re-fetching slakpiinstance.");
                entity = service.Retrieve(
                    "slakpiinstance",
                    context.PrimaryEntityId,
                    new ColumnSet("status", "regardingobjectid", "name"));
            }

            var statusOsv = entity.Contains("status") ? entity["status"] as OptionSetValue : null;
            if (statusOsv == null)
            {
                tracer.Trace("[SlaBreachPlugin] No status value on entity — exiting.");
                return;
            }

            var status = statusOsv.Value;
            if (status != 3 && status != 4)
            {
                tracer.Trace($"[SlaBreachPlugin] Status {status} is neither Warning(3) nor Breached(4) — exiting.");
                return;
            }

            tracer.Trace($"[SlaBreachPlugin] SLA status = {status} ({(status == 3 ? "Warning" : "Breached")}).");

            // STEP 2 — Get parent Case
            var regardingRef = entity.Contains("regardingobjectid")
                ? entity["regardingobjectid"] as EntityReference
                : null;

            if (regardingRef == null)
            {
                tracer.Trace("[SlaBreachPlugin] regardingobjectid missing — exiting.");
                return;
            }

            var regardingId = regardingRef.Id;
            var incident = service.Retrieve(
                "incident",
                regardingId,
                new ColumnSet("incidentid", "title", "imi_casetype", "imi_region",
                              "imi_isescalated", "ownerid", "ticketnumber"));

            // STEP 3 — Guard: already escalated
            if (incident.Contains("imi_isescalated") && incident["imi_isescalated"] as bool? == true)
            {
                tracer.Trace("[SlaBreachPlugin] Case already escalated — exiting.");
                return;
            }

            // STEP 4 — Update case (Breach only)
            if (status == 4)
            {
                var update = new Entity("incident", regardingId);
                update["imi_isescalated"] = true;
                update["prioritycode"] = new OptionSetValue(1); // High
                service.Update(update);

                OfficerHelper.AddToQueue(service, OfficerHelper.QueueEscalatedCases, regardingId);
                tracer.Trace("[SlaBreachPlugin] Case marked escalated and added to escalated queue.");
            }

            // STEP 5 — Resolve supervisors
            var region = incident.Contains("imi_region") ? incident["imi_region"] as string ?? "" : "";
            var supervisors = OfficerHelper.GetTeamLeads(service, region);
            tracer.Trace($"[SlaBreachPlugin] Found {supervisors.Count} team lead(s) for region '{region}'.");

            // STEP 6 — Create Escalation Log (Breach only)
            if (status == 4)
            {
                var escalationLog = new Entity("imi_escalationlog");
                escalationLog["imi_name"] = "ESC-" + DateTime.UtcNow.ToString("yyyyMMddHHmmss");
                escalationLog["imi_escalatedat"] = DateTime.UtcNow;
                escalationLog["imi_caseid"] = new EntityReference("incident", regardingId);
                escalationLog["imi_issupervisoracknowledged"] = false;

                if (supervisors.Count > 0)
                    escalationLog["imi_escalatedtouserid"] = new EntityReference("systemuser", supervisors[0].Id);

                service.Create(escalationLog);
                tracer.Trace("[SlaBreachPlugin] Escalation log created.");
            }

            // STEP 7 — Send notification email
            var toEmails = supervisors
                .Select(s => s.Contains("internalemailaddress") ? s["internalemailaddress"] as string : null)
                .Where(e => !string.IsNullOrEmpty(e))
                .ToList();

            if (toEmails.Count == 0)
            {
                tracer.Trace("[SlaBreachPlugin] No supervisor email addresses found — using OpsEmail fallback.");
                toEmails.Add(OfficerHelper.OpsEmail);
            }

            var caseTypeOsv = incident.Contains("imi_casetype")
                ? incident["imi_casetype"] as OptionSetValue
                : null;
            var caseType = caseTypeOsv != null ? caseTypeOsv.Value : 0;
            var caseTypeLabel = OfficerHelper.GetCaseTypeLabel(caseType);

            var title = incident.Contains("title") ? incident["title"] as string ?? "(no title)" : "(no title)";
            var ticketNumber = incident.Contains("ticketnumber") ? incident["ticketnumber"] as string ?? "" : "";
            var assignedOfficer = incident.Contains("ownerid")
                ? (incident["ownerid"] as EntityReference)?.Name ?? "Unassigned"
                : "Unassigned";
            var statusLabel = status == 3 ? "Warning" : "Breached";

            var subject = $"[ESCALATION] Case SLA {statusLabel} — Immediate Review Required";
            var body =
                $"<b>Case:</b> {title} ({ticketNumber})<br/>" +
                $"<b>SLA Status:</b> {statusLabel}<br/>" +
                $"<b>Assigned Officer:</b> {assignedOfficer}<br/>" +
                $"<b>Case Type:</b> {caseTypeLabel}<br/>" +
                $"<b>Region:</b> {region}<br/>" +
                "Please acknowledge in Dynamics 365 and add a resolution note.";

            EmailHelper.SendEmail(
                service, tracer,
                new EntityReference("incident", regardingId),
                toEmails, subject, body);

            // STEP 8 — Urgent SMS placeholder
            if (caseType == 100000006)
            {
                tracer.Trace("[SlaBreachPlugin] TODO Phase 2: SMS notification for urgent breach");
                // No action — Phase 2 item
            }

            tracer.Trace("[SlaBreachPlugin] Execution complete.");
        }
    }
}

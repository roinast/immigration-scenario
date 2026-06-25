using System;
using System.Collections.Generic;
using System.Linq;
using ImmConnect.Plugins.Helpers;
using Microsoft.Xrm.Sdk;
using Microsoft.Xrm.Sdk.Query;

namespace ImmConnect.Plugins
{
    /// <summary>
    /// Post-Create async plugin on incident.
    /// Attempts to auto-assign the new case to an eligible officer.
    /// Falls back to the Unassigned queue + team-lead email if no officer is available.
    /// BRule-01, BRule-02, BRule-04.
    /// </summary>
    public class AutoAssignPlugin : PluginBase
    {
        private const int UrgentCaseType = 100000006;

        protected override void Execute(
            IPluginExecutionContext context,
            IOrganizationService service,
            ITracingService tracer)
        {
            try
            {
                // STEP 1 — Read trigger context
                var incidentId = context.PrimaryEntityId;
                tracer.Trace($"[AutoAssignPlugin] Processing incident {incidentId}");

                // Re-fetch to guarantee all attributes are present (Post-Create Target
                // may only contain the columns explicitly set by the caller).
                var incident = service.Retrieve(
                    "incident",
                    incidentId,
                    new ColumnSet("title", "imi_casetype", "imi_region", "imi_assignmentthresholdhr", "createdon"));

                var caseType      = GetIntAttribute(incident, "imi_casetype", 0);
                var region        = GetStringAttribute(incident, "imi_region", "");
                var thresholdHrs  = GetIntAttribute(incident, "imi_assignmentthresholdhr", 2);
                var title         = GetStringAttribute(incident, "title", "(No Title)");
                var createdOn     = incident.Contains("createdon") ? (DateTime?)incident["createdon"] : null;
                var caseTypeLabel = OfficerHelper.GetCaseTypeLabel(caseType);

                // STEP 2 — Priority flag and queue routing (BRule-04)
                var isUrgent    = caseType == UrgentCaseType;
                var targetQueue = isUrgent ? OfficerHelper.QueueUrgentCases : OfficerHelper.QueueNewCases;
                OfficerHelper.AddToQueue(service, targetQueue, incidentId);
                tracer.Trace($"[AutoAssignPlugin] Queued. isUrgent={isUrgent}, type={caseTypeLabel}, region={region}");

                // STEP 3 — Query eligible officers and filter by available capacity (BRule-02)
                var officers = OfficerHelper.GetEligibleOfficers(service, region, caseTypeLabel);
                var eligible = new List<(Entity Officer, int Load)>();
                foreach (var officer in officers)
                {
                    var load    = OfficerHelper.GetActiveCaseload(service, officer.Id);
                    var maxLoad = officer.Contains("imi_maxcaseload") && officer["imi_maxcaseload"] is int m ? m : 0;
                    if (load < maxLoad)
                        eligible.Add((officer, load));
                }
                tracer.Trace($"[AutoAssignPlugin] Officers with remaining capacity: {eligible.Count}");

                // STEP 4 — Select assignee
                if (eligible.Count == 0)
                {
                    FallbackNoOfficer(service, tracer, incidentId, title, caseTypeLabel, region, createdOn, thresholdHrs);
                    return;
                }

                Entity selected;
                if (isUrgent)
                {
                    // Lowest current caseload wins (BRule-04)
                    selected = eligible.OrderBy(e => e.Load).First().Officer;
                }
                else
                {
                    // Round-robin by incident GUID hash
                    var index = Math.Abs(incidentId.GetHashCode() % eligible.Count);
                    selected = eligible[index].Officer;
                }

                // STEP 5 — Assign case
                var update = new Entity("incident", incidentId);
                update["ownerid"] = new EntityReference("systemuser", selected.Id);
                service.Update(update);
                tracer.Trace($"[AutoAssignPlugin] Assigned to officer {selected.Id} " +
                             $"({selected.GetAttributeValue<string>("fullname")})");
            }
            catch (Exception ex)
            {
                // Async plugin — swallow and trace; never throw (would cause retries).
                tracer.Trace($"[AutoAssignPlugin] ERROR ({ex.GetType().Name}): {ex.Message}\n{ex.StackTrace}");
            }
        }

        // -----------------------------------------------------------------
        // STEP 6 — Fallback: no eligible officer found
        // -----------------------------------------------------------------
        private static void FallbackNoOfficer(
            IOrganizationService service,
            ITracingService tracer,
            Guid incidentId,
            string title,
            string caseTypeLabel,
            string region,
            DateTime? createdOn,
            int thresholdHours)
        {
            try
            {
                // Route to Unassigned queue
                OfficerHelper.AddToQueue(service, OfficerHelper.QueueUnassigned, incidentId);
                tracer.Trace("[AutoAssignPlugin] Fallback — case added to Unassigned queue.");

                // Resolve notification recipients
                var teamLeads  = OfficerHelper.GetTeamLeads(service, region);
                var recipients = teamLeads
                    .Where(u => u.Contains("internalemailaddress") &&
                                u["internalemailaddress"] is string addr &&
                                !string.IsNullOrWhiteSpace(addr))
                    .Select(u => (string)u["internalemailaddress"])
                    .ToList();

                if (recipients.Count == 0)
                {
                    recipients.Add(OfficerHelper.OpsEmail);
                    tracer.Trace("[AutoAssignPlugin] No team leads found — using OpsEmail.");
                }

                var createdStr = createdOn.HasValue
                    ? createdOn.Value.ToString("yyyy-MM-dd HH:mm") + " UTC"
                    : "N/A";

                var body =
                    $"A new case could not be automatically assigned because no eligible officer was available.\r\n\r\n" +
                    $"Case Details:\r\n" +
                    $"  Title         : {title}\r\n" +
                    $"  Type          : {caseTypeLabel}\r\n" +
                    $"  Region        : {region}\r\n" +
                    $"  Created       : {createdStr}\r\n" +
                    $"  SLA Threshold : {thresholdHours} hour(s)\r\n\r\n" +
                    $"Please assign this case manually as soon as possible.";

                var regarding = new EntityReference("incident", incidentId);
                EmailHelper.SendEmail(
                    service, tracer, regarding, recipients,
                    "[ACTION REQUIRED] Case Unassigned — No Eligible Officer Found",
                    body);

                // Backup high-priority Task on the incident (BRule-01 safety net)
                var task = new Entity("task");
                task["subject"]             = "[ACTION REQUIRED] Case Unassigned — No Eligible Officer Found";
                task["description"]         = body;
                task["prioritycode"]        = new OptionSetValue(2); // High
                task["regardingobjectid"]   = new EntityReference("incident", incidentId);
                service.Create(task);
                tracer.Trace("[AutoAssignPlugin] Backup Task created on incident.");
            }
            catch (Exception ex)
            {
                tracer.Trace($"[AutoAssignPlugin] FallbackNoOfficer ERROR ({ex.GetType().Name}): {ex.Message}");
            }
        }
    }
}

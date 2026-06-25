using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using ImmConnect.Plugins.Helpers;
using Microsoft.Xrm.Sdk;
using Microsoft.Xrm.Sdk.Query;

namespace ImmConnect.Plugins
{
    /// <summary>
    /// Async plugin triggered by the unbound custom action imi_CheckUnassignedCases.
    /// Scans for active cases that have been unassigned beyond their SLA assignment
    /// threshold and sends a grouped alert email per region to team leads.
    /// BRule-01, BRule-03.
    /// </summary>
    public class UnassignedAlertPlugin : PluginBase
    {
        private const int DefaultThresholdHours = 2;

        protected override void Execute(
            IPluginExecutionContext context,
            IOrganizationService service,
            ITracingService tracer)
        {
            try
            {
                var now = DateTime.UtcNow;

                // STEP 1 — Compute default cutoff window
                var cutoffTime = now.AddHours(-DefaultThresholdHours);
                tracer.Trace($"[UnassignedAlertPlugin] Running. UtcNow={now:O}, defaultCutoff={cutoffTime:O}");

                // STEP 2 — Query unassigned active cases created before the cutoff
                // (page size 100; ownerid=null means not yet assigned to any user).
                var cutoffStr = cutoffTime.ToString("yyyy-MM-ddTHH:mm:ss");
                var fetchXml = $@"<fetch count='100' page='1'>
  <entity name='incident'>
    <attribute name='incidentid'/>
    <attribute name='title'/>
    <attribute name='ticketnumber'/>
    <attribute name='imi_casetype'/>
    <attribute name='imi_region'/>
    <attribute name='createdon'/>
    <attribute name='imi_assignmentthresholdhr'/>
    <filter type='and'>
      <condition attribute='statecode' operator='eq' value='0'/>
      <condition attribute='ownerid' operator='null'/>
      <condition attribute='createdon' operator='lt' value='{cutoffStr}'/>
    </filter>
    <order attribute='createdon' descending='false'/>
  </entity>
</fetch>";

                var rawCases = service.RetrieveMultiple(new FetchExpression(fetchXml)).Entities;
                tracer.Trace($"[UnassignedAlertPlugin] Unassigned cases retrieved: {rawCases.Count}");

                // STEP 3 — Per-case threshold refinement (BRule-03: SLA starts at creation)
                var alertList = new List<Entity>();
                foreach (var c in rawCases)
                {
                    var effectiveThreshold = c.Contains("imi_assignmentthresholdhr") &&
                                            c["imi_assignmentthresholdhr"] is int t
                        ? t
                        : DefaultThresholdHours;

                    var createdOn  = c.Contains("createdon") ? (DateTime)c["createdon"] : now;
                    var caseCutoff = createdOn.AddHours(effectiveThreshold);

                    if (now > caseCutoff)
                        alertList.Add(c);
                }
                tracer.Trace($"[UnassignedAlertPlugin] Cases exceeding individual threshold: {alertList.Count}");

                // STEP 4 — Group by region and send one alert email per region
                if (alertList.Count == 0)
                {
                    tracer.Trace("[UnassignedAlertPlugin] No threshold violations. Exiting.");
                    return;
                }

                var byRegion = alertList.GroupBy(c =>
                    c.Contains("imi_region") && c["imi_region"] is string r ? r : "");

                foreach (var group in byRegion)
                {
                    var region      = group.Key;
                    var regionCases = group.ToList();

                    // Resolve recipients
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
                        tracer.Trace($"[UnassignedAlertPlugin] No team leads for region '{region}' — using OpsEmail.");
                    }

                    var regionDisplay = string.IsNullOrEmpty(region) ? "(No Region)" : region;
                    var subject       = $"[ALERT] {regionCases.Count} Unassigned Case(s) Exceeding Threshold — {regionDisplay}";
                    var body          =
                        $"<p>The following case(s) in region <strong>{HtmlEncode(regionDisplay)}</strong> " +
                        $"have been unassigned beyond their SLA assignment threshold and require immediate attention.</p>" +
                        BuildHtmlTable(regionCases);

                    // regardingobjectid = null because this is an unbound action with no single record
                    EmailHelper.SendEmail(service, tracer, null, recipients, subject, body);
                    tracer.Trace($"[UnassignedAlertPlugin] Alert sent for region '{regionDisplay}' — {regionCases.Count} case(s).");
                }
            }
            catch (Exception ex)
            {
                // Async plugin — swallow and trace; never throw.
                tracer.Trace($"[UnassignedAlertPlugin] ERROR ({ex.GetType().Name}): {ex.Message}\n{ex.StackTrace}");
            }
        }

        // -----------------------------------------------------------------
        // Helpers
        // -----------------------------------------------------------------

        private static string BuildHtmlTable(List<Entity> cases)
        {
            var sb = new StringBuilder();
            sb.Append("<table border='1' cellpadding='4' cellspacing='0'>");
            sb.Append("<tr>" +
                      "<th>Case ID</th>" +
                      "<th>Title</th>" +
                      "<th>Type</th>" +
                      "<th>Created (UTC)</th>" +
                      "<th>Threshold (hrs)</th>" +
                      "</tr>");

            foreach (var c in cases)
            {
                // ticketnumber is the human-readable case number (e.g. CAS-0001-XXXX)
                var ticket = c.Contains("ticketnumber") && c["ticketnumber"] is string tn
                    ? tn
                    : c.Id.ToString();

                var title = c.Contains("title") && c["title"] is string t ? t : "";

                var caseTypeVal = c.Contains("imi_casetype") && c["imi_casetype"] is OptionSetValue osv
                    ? osv.Value
                    : 0;
                var typeLabel = OfficerHelper.GetCaseTypeLabel(caseTypeVal);

                var created = c.Contains("createdon")
                    ? ((DateTime)c["createdon"]).ToString("yyyy-MM-dd HH:mm")
                    : "";

                var threshold = c.Contains("imi_assignmentthresholdhr") &&
                                c["imi_assignmentthresholdhr"] is int th
                    ? th.ToString()
                    : DefaultThresholdHours.ToString();

                sb.Append("<tr>");
                sb.Append($"<td>{HtmlEncode(ticket)}</td>");
                sb.Append($"<td>{HtmlEncode(title)}</td>");
                sb.Append($"<td>{HtmlEncode(typeLabel)}</td>");
                sb.Append($"<td>{created}</td>");
                sb.Append($"<td>{threshold}</td>");
                sb.Append("</tr>");
            }

            sb.Append("</table>");
            return sb.ToString();
        }

        private static string HtmlEncode(string value)
        {
            if (string.IsNullOrEmpty(value)) return value ?? "";
            return value
                .Replace("&", "&amp;")
                .Replace("<", "&lt;")
                .Replace(">", "&gt;")
                .Replace("\"", "&quot;")
                .Replace("'", "&#39;");
        }
    }
}

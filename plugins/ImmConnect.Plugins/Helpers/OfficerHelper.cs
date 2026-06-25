using System;
using System.Collections.Generic;
using System.Linq;
using Microsoft.Xrm.Sdk;
using Microsoft.Xrm.Sdk.Query;

namespace ImmConnect.Plugins.Helpers
{
    public static class OfficerHelper
    {
        // Role GUIDs — verified same in ccenter and org1b64fa35
        public static readonly Guid TeamLeadRoleId = new Guid("89782058-1e6f-f111-ab0c-000d3a3827c9");
        public static readonly Guid OfficerRoleId  = new Guid("f659a3fb-1d6f-f111-ab0c-000d3a3827c9");

        // Queue GUIDs in org1b64fa35
        public static readonly Guid QueueNewCases       = new Guid("452979eb-1070-f111-ab0d-6045bd0a8c1b");
        public static readonly Guid QueueUrgentCases    = new Guid("492979eb-1070-f111-ab0d-6045bd0a8c1b");
        public static readonly Guid QueueEscalatedCases = new Guid("4d2979eb-1070-f111-ab0d-6045bd0a8c1b");
        public static readonly Guid QueueUnassigned     = new Guid("522979eb-1070-f111-ab0d-6045bd0a8c1b");

        public static readonly string OpsEmail = "admin@M365x22055936.onmicrosoft.com";

        /// <summary>Returns systemuser records matching region and having imi_maxcaseload set.</summary>
        public static List<Entity> GetEligibleOfficers(IOrganizationService service, string region, string caseTypeLabel)
        {
            var fetch = $@"
<fetch>
  <entity name='systemuser'>
    <attribute name='systemuserid'/>
    <attribute name='fullname'/>
    <attribute name='internalemailaddress'/>
    <attribute name='imi_maxcaseload'/>
    <attribute name='imi_casetypespecialisation'/>
    <attribute name='imi_region'/>
    <filter type='and'>
      <condition attribute='isdisabled' operator='eq' value='0'/>
      <condition attribute='imi_region' operator='eq' value='{region}'/>
      <condition attribute='imi_maxcaseload' operator='not-null'/>
    </filter>
  </entity>
</fetch>";
            var results = service.RetrieveMultiple(new FetchExpression(fetch));
            // Filter by case type specialisation (contains check)
            return results.Entities
                .Where(u =>
                {
                    var spec = u.Contains("imi_casetypespecialisation")
                        ? u["imi_casetypespecialisation"] as string ?? ""
                        : "";
                    return string.IsNullOrEmpty(spec) || spec.IndexOf(caseTypeLabel, StringComparison.OrdinalIgnoreCase) >= 0;
                })
                .ToList();
        }

        /// <summary>Returns count of active cases owned by this officer.</summary>
        public static int GetActiveCaseload(IOrganizationService service, Guid officerId)
        {
            var query = new QueryExpression("incident")
            {
                ColumnSet = new ColumnSet("incidentid"),
                Criteria = new FilterExpression(LogicalOperator.And)
            };
            query.Criteria.AddCondition("ownerid", ConditionOperator.Equal, officerId);
            query.Criteria.AddCondition("statecode", ConditionOperator.Equal, 0);
            var results = service.RetrieveMultiple(query);
            return results.Entities.Count;
        }

        /// <summary>Returns team lead users for a given region.</summary>
        public static List<Entity> GetTeamLeads(IOrganizationService service, string region)
        {
            var fetch = $@"
<fetch>
  <entity name='systemuser'>
    <attribute name='systemuserid'/>
    <attribute name='fullname'/>
    <attribute name='internalemailaddress'/>
    <attribute name='imi_region'/>
    <filter type='and'>
      <condition attribute='isdisabled' operator='eq' value='0'/>
      {(string.IsNullOrEmpty(region) ? "" : $"<condition attribute='imi_region' operator='eq' value='{region}'/>")}
    </filter>
    <link-entity name='systemuserroles' from='systemuserid' to='systemuserid' intersect='true'>
      <link-entity name='role' from='roleid' to='roleid'>
        <filter>
          <condition attribute='roleid' operator='eq' value='{TeamLeadRoleId}'/>
        </filter>
      </link-entity>
    </link-entity>
  </entity>
</fetch>";
            return service.RetrieveMultiple(new FetchExpression(fetch)).Entities.ToList();
        }

        /// <summary>Add a case to a Dataverse queue.</summary>
        public static void AddToQueue(IOrganizationService service, Guid queueId, Guid caseId)
        {
            var request = new OrganizationRequest("AddToQueue")
            {
                ["DestinationQueueId"] = queueId,
                ["Target"] = new EntityReference("incident", caseId)
            };
            service.Execute(request);
        }

        public static string GetCaseTypeLabel(int caseTypeValue)
        {
            return caseTypeValue switch
            {
                100000000 => "Visa Application",
                100000001 => "Work Permit",
                100000002 => "Asylum",
                100000003 => "Residency",
                100000004 => "Citizenship",
                100000005 => "Family Reunion",
                100000006 => "Urgent",
                _ => $"Unknown ({caseTypeValue})"
            };
        }
    }
}

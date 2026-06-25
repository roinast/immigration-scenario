using System;
using System.Collections.Generic;
using Microsoft.Xrm.Sdk;
using Microsoft.Xrm.Sdk.Messages;

namespace ImmConnect.Plugins.Helpers
{
    /// <summary>
    /// Sends Dataverse Email Activity records. Works without external connectors —
    /// uses the Dataverse internal mail system (requires a mailbox configured on
    /// the sender queue/user; falls back to creating a Task if send fails).
    /// </summary>
    public static class EmailHelper
    {
        private const string SystemFromEmail = "admin@M365x22055936.onmicrosoft.com";

        /// <summary>
        /// Creates and sends a Dataverse email activity.
        /// </summary>
        public static void SendEmail(
            IOrganizationService service,
            ITracingService tracer,
            EntityReference regarding,
            IEnumerable<string> toAddresses,
            string subject,
            string body)
        {
            try
            {
                var email = new Entity("email");
                email["subject"] = subject;
                email["description"] = body;
                email["directioncode"] = true; // outgoing

                if (regarding != null)
                    email["regardingobjectid"] = regarding;

                var toParties = new List<Entity>();
                foreach (var address in toAddresses)
                {
                    var party = new Entity("activityparty");
                    party["addressused"] = address;
                    party["participationtypemask"] = new OptionSetValue(2); // To
                    toParties.Add(party);
                }

                // From: system queue or first available sender
                var fromParty = new Entity("activityparty");
                fromParty["addressused"] = SystemFromEmail;
                fromParty["participationtypemask"] = new OptionSetValue(1); // From

                email["to"] = toParties.ToArray();
                email["from"] = new[] { fromParty };

                var emailId = service.Create(email);

                var sendRequest = new OrganizationRequest("SendEmail")
                {
                    ["EmailId"] = emailId,
                    ["IssueSend"] = true,
                    ["TrackingToken"] = string.Empty
                };
                service.Execute(sendRequest);

                tracer.Trace($"[EmailHelper] Email sent — Subject: {subject}");
            }
            catch (Exception ex)
            {
                tracer.Trace($"[EmailHelper] Email send failed (creating Task fallback): {ex.Message}");
                // Fallback: create a Task activity so the notification is not lost
                CreateTaskFallback(service, regarding, subject, body);
            }
        }

        private static void CreateTaskFallback(
            IOrganizationService service,
            EntityReference regarding,
            string subject,
            string body)
        {
            var task = new Entity("task");
            task["subject"] = $"[EMAIL FAILED] {subject}";
            task["description"] = body;
            task["prioritycode"] = new OptionSetValue(2); // High
            if (regarding != null)
                task["regardingobjectid"] = regarding;
            service.Create(task);
        }
    }
}

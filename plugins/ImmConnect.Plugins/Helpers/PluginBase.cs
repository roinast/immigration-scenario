using System;
using Microsoft.Xrm.Sdk;

namespace ImmConnect.Plugins.Helpers
{
    /// <summary>
    /// Base class for all ImmConnect plugins. Provides typed context accessors
    /// and a safe Execute wrapper that converts unhandled exceptions to InvalidPluginExecutionException.
    /// </summary>
    public abstract class PluginBase : IPlugin
    {
        public void Execute(IServiceProvider serviceProvider)
        {
            var context = (IPluginExecutionContext)serviceProvider.GetService(typeof(IPluginExecutionContext));
            var factory = (IOrganizationServiceFactory)serviceProvider.GetService(typeof(IOrganizationServiceFactory));
            var tracer = (ITracingService)serviceProvider.GetService(typeof(ITracingService));
            var service = factory.CreateOrganizationService(null); // system user

            try
            {
                Execute(context, service, tracer);
            }
            catch (InvalidPluginExecutionException)
            {
                throw;
            }
            catch (Exception ex)
            {
                tracer.Trace($"[ImmConnect] Unhandled exception in {GetType().Name}: {ex}");
                throw new InvalidPluginExecutionException($"ImmConnect plugin error ({GetType().Name}): {ex.Message}", ex);
            }
        }

        protected abstract void Execute(IPluginExecutionContext context, IOrganizationService service, ITracingService tracer);

        protected static Guid GetGuidAttribute(Entity entity, string attributeName)
        {
            if (entity.Contains(attributeName) && entity[attributeName] is EntityReference er)
                return er.Id;
            return Guid.Empty;
        }

        protected static string GetStringAttribute(Entity entity, string attributeName, string defaultValue = "")
        {
            return entity.Contains(attributeName) && entity[attributeName] is string s ? s : defaultValue;
        }

        protected static int GetIntAttribute(Entity entity, string attributeName, int defaultValue = 0)
        {
            if (entity.Contains(attributeName))
            {
                if (entity[attributeName] is int i) return i;
                if (entity[attributeName] is OptionSetValue osv) return osv.Value;
            }
            return defaultValue;
        }

        protected static bool GetBoolAttribute(Entity entity, string attributeName, bool defaultValue = false)
        {
            return entity.Contains(attributeName) && entity[attributeName] is bool b ? b : defaultValue;
        }
    }
}

using MediaBrowser.Common.Configuration;
using MediaBrowser.Common.Plugins;
using MediaBrowser.Model.Plugins;
using MediaBrowser.Model.Serialization;

namespace Jellyfin.Plugin.Jellify;

/// <summary>Server endpoints for the Jellify music client.</summary>
public class Plugin : BasePlugin<BasePluginConfiguration>
{
    public Plugin(IApplicationPaths applicationPaths, IXmlSerializer xmlSerializer)
        : base(applicationPaths, xmlSerializer)
    {
    }

    public override string Name => "Jellify";

    public override Guid Id => Guid.Parse("5f2a7c1e-3b8d-4e6a-9c41-0d7e2b6a8f13");

    public override string Description => "Endpoints for the Jellify music client, such as an A to Z index of the library.";
}

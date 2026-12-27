using UnrealBuildTool;

public class UrbanXEditorTarget : TargetRules
{
    public UrbanXEditorTarget(TargetInfo target) : base(target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V5;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_6;
        ExtraModuleNames.AddRange(new[] {"UrbanX", "UrbanXEditor"});
    }
}

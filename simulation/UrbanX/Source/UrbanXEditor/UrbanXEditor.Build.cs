using UnrealBuildTool;

public class UrbanXEditor : ModuleRules
{
    public UrbanXEditor(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] {"Core","CoreUObject","Engine","UnrealEd","UrbanX"});
    }
}

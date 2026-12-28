using UnrealBuildTool;
using System.IO;

public class UrbanX : ModuleRules
{
    public UrbanX(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] {"Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput"});
        PrivateDependencyModuleNames.AddRange(new[] {"LevelSequence", "MovieScene", "Json", "ProceduralMeshComponent", "Niagara"});
        PrivateIncludePaths.Add(Path.GetFullPath(Path.Combine(ModuleDirectory, "../../../core")));
    }
}

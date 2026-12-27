#include "UrbanImportLibrary.h"
#include "Editor.h"
#include "Engine/World.h"
#include "WorldPartition/WorldPartition.h"

bool UUrbanImportLibrary::EnableStreaming()
{
    UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
    auto* Partition = World ? World->GetWorldPartition() : nullptr;
    if (!Partition) return false;
    Partition->Modify();
    Partition->SetEnableStreaming(true);
    return Partition->IsStreamingEnabled();
}

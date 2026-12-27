#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "UrbanCell.generated.h"

class UBoxComponent;
class UInstancedStaticMeshComponent;

UCLASS()
class URBANX_API AUrbanCell : public AActor
{
    GENERATED_BODY()
public:
    AUrbanCell();
    UPROPERTY(EditAnywhere,Category="UrbanX") bool bBuildingOverlay = false;
protected:
    virtual void BeginPlay() override;
private:
    UPROPERTY() TObjectPtr<UBoxComponent> Extent;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Lines;
};

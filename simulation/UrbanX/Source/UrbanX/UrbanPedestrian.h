#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "UrbanPedestrian.generated.h"

class UStaticMeshComponent;

// Anatomical scale and footfall proxy for clearance review only.
UCLASS()
class URBANX_API AUrbanPedestrian : public AActor
{
    GENERATED_BODY()
public:
    AUrbanPedestrian();
    void Pose(double TravelCm,int32 Id);
private:
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Parts;
    void Segment(int32 Index, FVector A, FVector B, double Radius);
    bool bTinted = false;
};

#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "UrbanStreetSound.generated.h"

struct FStreetAudio;
class USoundWaveProcedural;
class UAudioComponent;
class UUrbanWorld;

UCLASS()
class URBANX_API UUrbanStreetSound : public UActorComponent
{
    GENERATED_BODY()
public:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    void UpdateListener(UUrbanWorld& City, FVector Vehicle, FVector Velocity, bool HasTraffic);
private:
    TSharedPtr<FStreetAudio> State;
    UPROPERTY() TObjectPtr<USoundWaveProcedural> Wave;
    UPROPERTY() TObjectPtr<UAudioComponent> Output;
};

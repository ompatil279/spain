#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "UrbanCapture.generated.h"

// Observer only. A take can never supply a position or rotation to the pawn.
UCLASS()
class URBANX_API UUrbanCapture : public UActorComponent
{
    GENERATED_BODY()
public:
    UUrbanCapture();
    void Start(int32 Seconds);
    bool Recording() const { return Duration!=0; }
    virtual void TickComponent(float DeltaTime,ELevelTick TickType,FActorComponentTickFunction* Function) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
    void Finish(bool Complete);
    TArray<FString> Rows;
    int32 Duration=0;
    double Started=0;
    double Previous=0;
    double LastMemory=-1;
    uint64 Memory=0;
    bool RestoreHUD=false;
};

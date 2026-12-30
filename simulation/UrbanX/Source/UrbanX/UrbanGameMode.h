#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "UrbanGameMode.generated.h"

class UInputMappingContext;
struct FInputActionValue;

UCLASS()
class URBANX_API AUrbanGameMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    AUrbanGameMode();
};

UCLASS()
class URBANX_API AUrbanHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override;
};

UCLASS()
class URBANX_API AUrbanWalker : public ACharacter
{
    GENERATED_BODY()
public:
    AUrbanWalker();
    virtual void Tick(float Seconds) override;
    virtual void CalcCamera(float Seconds, FMinimalViewInfo& Out) override;
    bool SwitchView(uint8 Index);
    uint8 CurrentView() const { return ViewIndex; }
    bool bDiagnostics = false;
    FString ViewNotice() const;
    FString PlanningReadout() const;
    void PlacePin();
    FString ShopPrompt(bool bUse) const;
    virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
    UPROPERTY() TObjectPtr<UInputMappingContext> Mapping;
    TWeakObjectPtr<class UEnhancedInputLocalPlayerSubsystem> InputSystem;
    void RemoveMapping();
    uint8 ViewIndex = 0;
    FString Notice;
    double NoticeUntil = 0;
    bool bPinned = false;
    FVector Pin = FVector::ZeroVector;
    FVector Lens = FVector::ZeroVector;
    FRotator LensRotation = FRotator::ZeroRotator;
    FVector Travel = FVector::ZeroVector;
    float Fov = 90;
    float PhotoFov = 90;
    float Sensitivity = 1;
    bool bInvert = false;
    bool bComfort = false;
    double Stride = 0;
    UPROPERTY() TObjectPtr<class AUrbanPedestrian> Avatar;
    TWeakObjectPtr<AActor> VehicleTarget, PersonTarget;
    TWeakObjectPtr<class ULevelSequencePlayer> Sequence;
    void Move(FVector Direction);
    void Aim(float Horizontal, float Vertical);
    void Rise();
    void Descend();
    void CycleView();
    void SwitchKey(uint8 Index) { SwitchView(Index); }
    void NextTarget();
    void ValidateSubject();
    void StickInput(const FInputActionValue& Value,uint8 Axis);
    void SavePhoto();
    void RestorePhoto();
    friend class FUrbanPilotTest;
    bool CanStand(const FVector& Position) const;
    void Recover();
    FVector LastSafe = FVector::ZeroVector;
    bool bHasSafeGround = false;
    void Forward();
    void Back();
    void Left();
    void Right();
    void Turn(const FInputActionValue& Value);
    void Look(const FInputActionValue& Value);
    void Freeze();
    void Step();
    void Restart();
    void ToggleDisplay();
    void Earlier();
    void Later();
    void Faster();
    void Slower();
    void CycleWeather();
    void CycleHour();
    void Take();
    void Profile();
    void Credits();
    void Graphics();
    void Mute();
    UPROPERTY() TObjectPtr<class UUrbanCapture> Capture;
};

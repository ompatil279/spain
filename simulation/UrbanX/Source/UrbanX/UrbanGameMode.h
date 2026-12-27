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
    virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
    UPROPERTY() TObjectPtr<UInputMappingContext> Mapping;
    TWeakObjectPtr<class UEnhancedInputLocalPlayerSubsystem> InputSystem;
    void RemoveMapping();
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

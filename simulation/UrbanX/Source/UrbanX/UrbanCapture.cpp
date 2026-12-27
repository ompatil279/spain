#include "UrbanCapture.h"
#include "UrbanWorld.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMemory.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

UUrbanCapture::UUrbanCapture()
{
    PrimaryComponentTick.bCanEverTick=true;
    PrimaryComponentTick.bStartWithTickEnabled=false;
    PrimaryComponentTick.TickGroup=TG_PostUpdateWork;
}

void UUrbanCapture::Start(int32 Seconds)
{
    if (Duration) { Finish(false); return; }
    auto* PC=UGameplayStatics::GetPlayerController(this,0);
    if (!PC || !PC->GetHUD() || (Seconds!=60 && Seconds!=90)) return;
    RestoreHUD=PC->GetHUD()->bShowHUD;
    PC->GetHUD()->bShowHUD=false;
    Duration=Seconds;
    Rows.Reset(20000);
    Rows.Add(TEXT("elapsed_s,frame_ms,tick,e_m,n_m,eye_z_m,yaw,pitch,fov,ram_bytes,width,height,rate,frozen,view,weather,seed"));
    Started=Previous=FPlatformTime::Seconds();
    LastMemory=-1;
    SetComponentTickEnabled(true);
    UE_LOG(LogUrbanX,Display,TEXT("Trace started for %d seconds"),Seconds);
}

void UUrbanCapture::TickComponent(float DeltaTime,ELevelTick TickType,FActorComponentTickFunction* Function)
{
    Super::TickComponent(DeltaTime,TickType,Function);
    if (!Duration) return;
    auto* PC=UGameplayStatics::GetPlayerController(this,0);
    auto* City=GetWorld()->GetSubsystem<UUrbanWorld>();
    if (!PC || !PC->PlayerCameraManager || !City || Rows.Num()>100000)
    {
        Finish(false);
        return;
    }
    const double Now=FPlatformTime::Seconds();
    const double Elapsed=Now-Started;
    if (Elapsed-LastMemory>=1)
    {
        Memory=FPlatformMemory::GetStats().UsedPhysical;
        LastMemory=Elapsed;
    }
    int32 Width=0,Height=0;
    PC->GetViewportSize(Width,Height);
    const FVector Eye=PC->PlayerCameraManager->GetCameraLocation()/100.;
    const FRotator Angles=PC->PlayerCameraManager->GetCameraRotation();
    Rows.Add(FString::Printf(TEXT("%.6f,%.4f,%lld,%.5f,%.5f,%.5f,%.3f,%.3f,%.3f,%llu,%d,%d,%.2f,%d,%d,%d,279"),
        Elapsed,(Now-Previous)*1000,City->SimulationTick(),Eye.Y,Eye.X,Eye.Z,Angles.Yaw,Angles.Pitch,
        PC->PlayerCameraManager->GetFOVAngle(),Memory,Width,Height,City->Speed(),int32(City->IsFrozen()),
        City->ViewTime,City->DesiredWeather));
    Previous=Now;
    if (Elapsed>=Duration) Finish(true);
}

void UUrbanCapture::Finish(bool Complete)
{
    if (!Duration) return;
    SetComponentTickEnabled(false);
    if (auto* PC=UGameplayStatics::GetPlayerController(this,0))
        if (PC->GetHUD()) PC->GetHUD()->bShowHUD=RestoreHUD;
    const FString Dir=FPaths::ProjectSavedDir()/TEXT("Traces");
    IFileManager::Get().MakeDirectory(*Dir,true);
    const FString File=Dir/FString::Printf(TEXT("%ds-%s-%s.csv"),Duration,
        Complete?TEXT("full"):TEXT("interrupted"),*FGuid::NewGuid().ToString());
    if (FFileHelper::SaveStringArrayToFile(Rows,*File,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
    {
        UE_LOG(LogUrbanX,Display,TEXT("Wrote %s"),*File);
    }
    else
    {
        UE_LOG(LogUrbanX,Error,TEXT("Trace write failed %s"),*File);
    }
    Duration=0;
    Rows.Reset();
}

void UUrbanCapture::EndPlay(const EEndPlayReason::Type Reason)
{
    Finish(false);
    Super::EndPlay(Reason);
}

#include "UrbanStreetSound.h"
#include "UrbanWorld.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Sound/SoundWaveProcedural.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "Soundscape.hpp"

struct FStreetAudio
{
    UrbanX::Soundscape Mix;
    FVector Previous = FVector::ZeroVector;
    double Travel = 0;
    int64 Tick = -1;
};

void UUrbanStreetSound::BeginPlay()
{
    Super::BeginPlay();
    if (GetWorld()->GetNetMode()==NM_DedicatedServer) return;
    std::vector<std::int16_t> Loop(UrbanX::LoopSamples);
    for (int32 I=0; I<2; ++I)
    {
        const FString Path = FPaths::ProjectContentDir()/FString::Printf(TEXT("UrbanXData/Square%d.uxpcm"),I);
        TArray<uint8> Bytes;
        if (!FFileHelper::LoadFileToArray(Bytes,*Path) || Bytes.Num()!=UrbanX::LoopSamples)
        {
            UE_LOG(LogUrbanX,Warning,TEXT("Missing street audio segment %d"),I);
            return;
        }
        FMemory::Memcpy(Loop.data()+I*UrbanX::LoopSamples/2,Bytes.GetData(),Bytes.Num());
    }
    State = MakeShared<FStreetAudio>();
    State->Mix.load(Loop);
    Wave = NewObject<USoundWaveProcedural>(this);
    Wave->SetSampleRate(UrbanX::AudioHz);
    Wave->NumChannels = 1;
    Wave->Duration = INDEFINITELY_LOOPING_DURATION;
    Output = NewObject<UAudioComponent>(GetOwner());
    Output->SetAutoActivate(false);
    Output->bAllowSpatialization = false;
    Output->SetSound(Wave);
    Output->RegisterComponent();
}

void UUrbanStreetSound::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Output) Output->Stop();
    State.Reset();
    Super::EndPlay(Reason);
}

void UUrbanStreetSound::UpdateListener(UUrbanWorld& City,FVector Vehicle,FVector Velocity,bool HasTraffic)
{
    auto* Camera = UGameplayStatics::GetPlayerCameraManager(this,0);
    auto* Player = UGameplayStatics::GetPlayerCharacter(this,0);
    if (!State || !Player || !Camera) return;
    const FVector Eye = Camera->GetCameraLocation();
    const int64 TickNow = City.SimulationTick();
    Output->SetPaused(City.IsFrozen() || City.bMuted);
    if (State->Tick<0 || TickNow<State->Tick || TickNow-State->Tick>30)
    {
        Wave->ResetAudio();
        State->Mix.seek(TickNow*(UrbanX::AudioHz/20));
        State->Travel=0;
    }
    State->Tick=TickNow;
    const double Travel = FVector::Dist2D(Eye,State->Previous);
    State->Previous=Eye;
    if (City.IsFrozen() || City.bMuted) return;
    if (Travel<60 && Player->GetCharacterMovement()->IsMovingOnGround()) State->Travel+=Travel;
    const int32 Count = 1600-Wave->GetAvailableAudioByteCount()/2;
    if (Count<=0) return;
    if (State->Travel>=73)
    {
        State->Mix.step();
        State->Travel=FMath::Fmod(State->Travel,73.);
    }
    FCollisionQueryParams Ignore;
    Ignore.AddIgnoredActor(Player);
    UrbanX::Listener L;
    L.roof=GetWorld()->LineTraceTestByChannel(Eye,Eye+FVector(0,0,12000),ECC_Visibility,Ignore)?1.:0.;
    L.paving=L.roof<.5;
    L.cafeMetres=FVector::Distance(Eye,FVector(-905,-2760,140))/100.;
    L.wind=City.WindMps;
    L.wet=City.RainFraction;
    if (HasTraffic)
    {
        L.vehicleMetres=FVector::Distance(Eye,Vehicle)/100.;
        L.vehicleSpeed=Velocity.Size()/100.;
        L.radialSpeed=FVector::DotProduct(Velocity-Player->GetVelocity(),(Vehicle-Eye).GetSafeNormal())/100.;
        L.occluded=GetWorld()->LineTraceTestByChannel(Eye,Vehicle,ECC_Visibility,Ignore);
    }
    TArray<int16> Buffer;
    Buffer.Reserve(Count);
    for (int32 I=0; I<Count; ++I)
        Buffer.Add(int16(FMath::Clamp(State->Mix.next(L).total(),-1.,1.)*32767.));
    Wave->QueueAudio(reinterpret_cast<const uint8*>(Buffer.GetData()),Buffer.Num()*sizeof(int16));
    if (!Output->IsPlaying()) Output->Play();
}

void UUrbanStreetSound::DoorOpened(FVector Position,float SpeedMps)
{
    if (!DoorSound || !DoorAttenuation || !FMath::IsFinite(SpeedMps) || FMath::Abs(SpeedMps)>.05f) return;
    if (auto* City = GetWorld()->GetSubsystem<UUrbanWorld>())
        if (!City->IsFrozen() && !City->bMuted)
            UGameplayStatics::PlaySoundAtLocation(this,DoorSound,Position,FRotator::ZeroRotator,
                .65f,1.f,0.f,DoorAttenuation);
}

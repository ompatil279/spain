#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "UrbanImportLibrary.generated.h"

UCLASS()
class UUrbanImportLibrary : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable,Category="UrbanX")
    static bool EnableStreaming();
};

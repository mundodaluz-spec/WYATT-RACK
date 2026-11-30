cmake_minimum_required (VERSION 3.22)
project (WMUSIC_RACK VERSION 2.0.0 LANGUAGES C CXX)

set (CMAKE_CXX_STANDARD 17)
set (CMAKE_CXX_STANDARD_REQUIRED ON)
# O código tem textos com acento em UTF-8; o MSVC precisa ser avisado, senão "SATURAÇÃO" vira lixo no Windows
if (MSVC)
    add_compile_options (/utf-8)
endif()
# runtime do C++ embutido no plugin: não depende do Visual C++ Redistributable do cliente
# (o runner do GitHub passou a compilar com um MSVC mais novo que a DLL instalada e os testes nem abriam)
set (CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
if (APPLE)
    set (CMAKE_OSX_DEPLOYMENT_TARGET "10.15" CACHE STRING "")
    set (CMAKE_OSX_ARCHITECTURES "arm64;x86_64" CACHE STRING "")
endif()

# JUCE: pasta ao lado (../JUCE) ou baixada pelo CMake
set (JUCE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../JUCE" CACHE PATH "Pasta do JUCE 8.0.4")
if (EXISTS "${JUCE_DIR}/CMakeLists.txt")
    add_subdirectory ("${JUCE_DIR}" JUCE)
else()
    include (FetchContent)
    FetchContent_Declare (JUCE GIT_REPOSITORY https://github.com/juce-framework/JUCE.git GIT_TAG 8.0.4 GIT_SHALLOW ON)
    FetchContent_MakeAvailable (JUCE)
endif()

set (FORMATS VST3 Standalone)
if (APPLE)
    list (APPEND FORMATS AU)
endif()

juce_add_plugin (WyattRack
    PRODUCT_NAME "WMusic Rack"
    COMPANY_NAME "WYATT Sounds"
    BUNDLE_ID "com.wyattsounds.wyattrack"
    PLUGIN_MANUFACTURER_CODE Wytt
    PLUGIN_CODE WyRk
    FORMATS ${FORMATS}
    IS_SYNTH FALSE
    NEEDS_MIDI_INPUT FALSE
    NEEDS_MIDI_OUTPUT FALSE
    EDITOR_WANTS_KEYBOARD_FOCUS TRUE
    COPY_PLUGIN_AFTER_BUILD FALSE
    VST3_CATEGORIES Fx
    AU_MAIN_TYPE kAudioUnitType_Effect
    DESCRIPTION "AI effects rack: describe the sound and the rack builds the chain")

juce_add_binary_data (WyattRackData SOURCES
    Resources/fonts/BarlowCondensed-Medium.ttf
    Resources/fonts/BarlowCondensed-SemiBold.ttf
    Resources/fonts/BarlowCondensed-Bold.ttf
    Resources/skin/metal.jpg
    Resources/skin/knob.png
    Resources/skin/btn_red.png
    Resources/skin/btn_cream.png
    Resources/skin/btn_dark.png
    Resources/skin/logo.png)

set (CORE_SOURCES
    Source/Engine/Catalog.cpp
    Source/Engine/Blocks.cpp
    Source/Engine/Rack.cpp
    Source/Brain/Treatment.cpp
    Source/Brain/Macros.cpp
    Source/Brain/LocalBrain.cpp
    Source/Brain/Analysis.cpp)

target_sources (WyattRack PRIVATE
    ${CORE_SOURCES}
    Source/Brain/CloudBrain.cpp
    Source/PluginProcessor.cpp
    Source/PluginEditor.cpp
    Source/UI/Labels.cpp
    Source/UI/Theme.cpp
    Source/UI/Visualizers.cpp
    Source/License/License.cpp
    ThirdParty/ed25519/verify.c
    ThirdParty/ed25519/fe.c
    ThirdParty/ed25519/ge.c
    ThirdParty/ed25519/sc.c
    ThirdParty/ed25519/sha512.c
    ThirdParty/ed25519/sign.c
    ThirdParty/ed25519/keypair.c)
# código C de terceiros: sem os avisos do JUCE
set_source_files_properties (ThirdParty/ed25519/verify.c ThirdParty/ed25519/fe.c ThirdParty/ed25519/ge.c ThirdParty/ed25519/sc.c
    ThirdParty/ed25519/sha512.c ThirdParty/ed25519/sign.c ThirdParty/ed25519/keypair.c PROPERTIES COMPILE_OPTIONS "$<$<C_COMPILER_ID:MSVC>:/W0>$<$<NOT:$<C_COMPILER_ID:MSVC>>:-w>")
target_include_directories (WyattRack PUBLIC ThirdParty)

target_compile_definitions (WyattRack PUBLIC
    JUCE_WEB_BROWSER=0
    JUCE_USE_CURL=1
    JUCE_LOAD_CURL_SYMBOLS_LAZILY=1
    JUCE_VST3_CAN_REPLACE_VST2=0
    JUCE_DISPLAY_SPLASH_SCREEN=0
    JUCE_REPORT_APP_USAGE=0
    JUCE_MODAL_LOOPS_PERMITTED=1)

target_link_libraries (WyattRack
    PRIVATE WyattRackData
            juce::juce_audio_utils
            juce::juce_dsp
            juce::juce_cryptography
    PUBLIC juce::juce_recommended_config_flags
           juce::juce_recommended_lto_flags
           juce::juce_recommended_warning_flags)

# ---------------------------------------------------------------- testes
option (WYATT_RACK_TESTS "Compilar os testes" ON)
if (WYATT_RACK_TESTS)
    add_executable (CoreTests Tests/CoreTests.cpp ${CORE_SOURCES})

    juce_add_console_app (PluginTests PRODUCT_NAME "WYATT RACK Testes")
    target_sources (PluginTests PRIVATE Tests/PluginTests.cpp)
    target_compile_definitions (PluginTests PRIVATE JUCE_WEB_BROWSER=0 JUCE_USE_CURL=1 JUCE_LOAD_CURL_SYMBOLS_LAZILY=1 JUCE_DISPLAY_SPLASH_SCREEN=0)
    target_link_libraries (PluginTests PRIVATE WyattRack WyattRackData juce::juce_audio_utils juce::juce_dsp juce::juce_recommended_config_flags)
endif()

# estresse de parâmetros (opcional; use com -DWYATT_TSAN=ON para o ThreadSanitizer)
if (WYATT_RACK_TESTS)
    juce_add_console_app (FuzzTests PRODUCT_NAME "WMusic Rack Fuzz")
    target_sources (FuzzTests PRIVATE Tests/FuzzTests.cpp)
    target_compile_definitions (FuzzTests PRIVATE JUCE_WEB_BROWSER=0 JUCE_USE_CURL=1 JUCE_LOAD_CURL_SYMBOLS_LAZILY=1 JUCE_DISPLAY_SPLASH_SCREEN=0)
    target_link_libraries (FuzzTests PRIVATE WyattRack WyattRackData juce::juce_audio_utils juce::juce_dsp juce::juce_recommended_config_flags)
endif()

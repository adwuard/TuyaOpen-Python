cmake_minimum_required(VERSION 3.16)

project(tuya_python_ext)

# Find Python
find_package(Python3 COMPONENTS Interpreter Development REQUIRED)

# Get Python include directories and libraries
execute_process(
    COMMAND ${Python3_EXECUTABLE} -c "import sysconfig; print(sysconfig.get_path('include'))"
    OUTPUT_VARIABLE PYTHON_INCLUDE_DIR
    OUTPUT_STRIP_TRAILING_WHITESPACE
)

execute_process(
    COMMAND ${Python3_EXECUTABLE} -c "import sysconfig; print(sysconfig.get_config_var('LIBDIR'))"
    OUTPUT_VARIABLE PYTHON_LIB_DIR
    OUTPUT_STRIP_TRAILING_WHITESPACE
)

# Set TuyaOpen paths
set(TUYAOPEN_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../TuyaOpen")
set(TUYAOPEN_SRC "${TUYAOPEN_ROOT}/src")
set(TUYAOPEN_PLATFORM "${TUYAOPEN_ROOT}/platform/linux")
# Use prebuilt artifacts from your_chat_bot/.build
set(TUYAOPEN_BUILD "${TUYAOPEN_ROOT}/apps/tuya.ai/your_chat_bot/.build")
set(TUYAOPEN_BUILD_INCLUDE "${TUYAOPEN_BUILD}/include")
set(TUYAOPEN_BUILD_LIB "${TUYAOPEN_BUILD}/lib")

# Include directories
include_directories(
    ${PYTHON_INCLUDE_DIR}
    ${TUYAOPEN_ROOT}
    ${TUYAOPEN_SRC}
    ${TUYAOPEN_PLATFORM}/include
    ${TUYAOPEN_ROOT}/platform/Ubuntu/tuyaos_adapter/include
    ${TUYAOPEN_ROOT}/platform/Ubuntu/tuyaos_adapter/include/security
    ${TUYAOPEN_ROOT}/boards/Ubuntu
    ${TUYAOPEN_ROOT}/tools/porting/adapter/security
    ${TUYAOPEN_BUILD_INCLUDE}
    ${TUYAOPEN_ROOT}/src/common/include
    ${TUYAOPEN_ROOT}/src/common/backoffAlgorithm/source/include
    ${TUYAOPEN_ROOT}/tools/porting/adapter/utilities/include
    ${TUYAOPEN_ROOT}/src/tal_system/include
    ${TUYAOPEN_ROOT}/src/tal_network/include
    ${TUYAOPEN_ROOT}/src/tal_wired/include
    ${TUYAOPEN_ROOT}/src/tal_kv/include
    ${TUYAOPEN_ROOT}/src/tal_kv/littlefs
    ${TUYAOPEN_ROOT}/src/tal_cli/include
    ${TUYAOPEN_ROOT}/src/tal_security/include
    ${TUYAOPEN_ROOT}/src/tal_driver/include
    ${TUYAOPEN_ROOT}/src/tuya_cloud_service/cloud
    ${TUYAOPEN_ROOT}/src/tuya_cloud_service/schema
    ${TUYAOPEN_ROOT}/src/tuya_cloud_service/netmgr
    ${TUYAOPEN_ROOT}/src/tuya_cloud_service/protocol
    ${TUYAOPEN_ROOT}/src/tuya_cloud_service/authorize
    ${TUYAOPEN_ROOT}/src/tuya_cloud_service/tls
    ${TUYAOPEN_ROOT}/src/libcjson/cJSON
    ${TUYAOPEN_ROOT}/src/libhttp/include
    ${TUYAOPEN_ROOT}/src/libmqtt/include
    ${TUYAOPEN_ROOT}/src/libtls/include
    ${TUYAOPEN_ROOT}/src/libtls/mbedtls-3.1.0/include
    ${TUYAOPEN_ROOT}/src/libtls/port
    ${TUYAOPEN_ROOT}/src/tuya_ai_basic/include
    ${TUYAOPEN_ROOT}/apps/tuya.ai/ai_components/ai_audio/include
    ${TUYAOPEN_ROOT}/apps/tuya.ai/your_chat_bot/include
)

# Source files for the extension
set(EXTENSION_SOURCES
    ${CMAKE_CURRENT_SOURCE_DIR}/_tuya_python.c
)

# Create Python extension module
Python3_add_library(_tuya_python MODULE ${EXTENSION_SOURCES})

# Link against TuyaOpen prebuilt libraries
target_link_directories(_tuya_python PRIVATE ${TUYAOPEN_BUILD_LIB})

target_link_libraries(_tuya_python
    PRIVATE
    ${Python3_LIBRARIES}
    pthread
    rt
    dl
    # TuyaOpen prebuilt libraries (order matters for static linking)
    tuyaapp
    tuyaos
    tuya_cloud_service
    tuya_ai_basic
    tal_system
    tal_network
    tal_wired
    tal_kv
    tal_cli
    tal_security
    tal_driver
    audio_codecs
    libmqtt
    libhttp
    libtls
    libcjson
    common
    Ubuntu
)

# Set output name (remove lib prefix on Linux)
set_target_properties(_tuya_python PROPERTIES
    PREFIX ""
    OUTPUT_NAME "_tuya_python"
)

# Compiler flags
target_compile_options(_tuya_python PRIVATE
    -fPIC
    -Wall
    -Wextra
)

# Platform-specific settings
if(CMAKE_SYSTEM_PROCESSOR MATCHES "arm" OR CMAKE_SYSTEM_PROCESSOR MATCHES "aarch64")
    message(STATUS "Building for ARM architecture (Raspberry Pi)")
    set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} -march=armv7-a -mfpu=neon")
elseif(CMAKE_SYSTEM_PROCESSOR MATCHES "x86_64" OR CMAKE_SYSTEM_PROCESSOR MATCHES "amd64")
    message(STATUS "Building for x86_64 architecture (PC)")
else()
    message(STATUS "Building for ${CMAKE_SYSTEM_PROCESSOR}")
endif()

# Installation
install(TARGETS _tuya_python
    LIBRARY DESTINATION ${CMAKE_CURRENT_SOURCE_DIR}
)


/**
 * @file tuya_kconfig_stub.h
 * @brief Minimal stub for tuya_kconfig.h when TuyaOpen is not fully built
 * 
 * This file provides minimal definitions for common CONFIG_ macros.
 * For production use, build TuyaOpen first to generate the real tuya_kconfig.h
 */

#ifndef TUYA_KCONFIG_H
#define TUYA_KCONFIG_H

/* Operating System */
#define OPERATING_SYSTEM SYSTEM_LINUX

/* Network Configuration */
#define ENABLE_WIFI 1
#define ENABLE_WIRED 1
#define ENABLE_LIBLWIP 0

/* Feature Flags - minimal set for Python wrapper */
#define ENABLE_CHAT_DISPLAY 0
#define ENABLE_KEYBOARD_INPUT 0
#define ENABLE_QRCODE 0
#define ENABLE_BUTTON 0
#define ENABLE_LED 0

/* Project Configuration */
#ifndef CONFIG_PROJECT_VERSION
#define CONFIG_PROJECT_VERSION "1.0.0"
#endif

#ifndef CONFIG_TUYA_PRODUCT_ID
#define CONFIG_TUYA_PRODUCT_ID ""
#endif

/* Platform Configuration */
#ifndef PLATFORM_NAME
#define PLATFORM_NAME "linux"
#endif

#ifndef PLATFORM_CHIP
#define PLATFORM_CHIP "NONE"
#endif

#ifndef PLATFORM_BOARD
#define PLATFORM_BOARD "NONE"
#endif

/* Version Information */
#ifndef OPEN_VERSION
#define OPEN_VERSION "0.0.0"
#endif

#ifndef OPEN_COMMIT
#define OPEN_COMMIT "unknown"
#endif

#ifndef PLATFORM_COMMIT
#define PLATFORM_COMMIT "unknown"
#endif

/* Project Name */
#ifndef PROJECT_NAME
#define PROJECT_NAME "tuya_python"
#endif

#ifndef PROJECT_VERSION
#define PROJECT_VERSION CONFIG_PROJECT_VERSION
#endif

#endif /* TUYA_KCONFIG_H */


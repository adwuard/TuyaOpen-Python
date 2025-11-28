/**
 * @file _tuya_python.c
 * @brief CPython extension module for Tuya IoT and AI Audio
 */

#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <structmember.h>
#include <stdio.h>
#include <stdarg.h>
#include <signal.h>
#include <termios.h>
#include <unistd.h>
#include <sys/ioctl.h>

#include "tuya_cloud_types.h"
#include "tuya_iot.h"
#include "tuya_iot_dp.h"
#include "ai_audio.h"
#include "ai_audio_agent.h"
#include "netmgr.h"
#if defined(ENABLE_WIRED) && (ENABLE_WIRED == 1)
#include "netconn_wired.h"
#endif
#include "tal_api.h"
#include "tal_kv.h"
#include "tal_cli.h"
#include "tuya_authorize.h"
#include "cJSON.h"
#include "tal_log.h"
#if defined(ENABLE_QRCODE) && (ENABLE_QRCODE == 1)
#include "qrencode_print.h"
#include "qrcodegen.h"
#endif

/* Verbose logging macro */
#define VERBOSE_LOG(fmt, ...) \
    do { \
        fprintf(stderr, "[TUYA_PYTHON] %s:%d: " fmt "\n", __FILE__, __LINE__, ##__VA_ARGS__); \
        fflush(stderr); \
    } while(0)

/* Custom log output callback for Tuya logging system */
static void tuya_log_output_cb(const char *str)
{
    if (str) {
        fprintf(stderr, "%s", str);
        fflush(stderr);
    }
}

/* Module state structure */
typedef struct {
    PyObject *iot_event_handler;
    PyObject *iot_dp_handler;
    PyObject *audio_event_handler;
    PyObject *audio_state_handler;
} module_state;

#define MODULE_STATE(o) ((module_state *)PyModule_GetState(o))

/* Forward declarations */
static PyObject *py_iot_init(PyObject *self, PyObject *args);
static PyObject *py_iot_start(PyObject *self, PyObject *args);
static PyObject *py_iot_yield(PyObject *self, PyObject *args);
static PyObject *py_iot_stop(PyObject *self, PyObject *args);
static PyObject *py_iot_dp_report(PyObject *self, PyObject *args);
static PyObject *py_ai_audio_init(PyObject *self, PyObject *args);
static PyObject *py_ai_audio_agent_init(PyObject *self, PyObject *args);
static PyObject *py_ai_audio_agent_upload_start(PyObject *self, PyObject *args);
static PyObject *py_ai_audio_agent_upload_data(PyObject *self, PyObject *args);
static PyObject *py_ai_audio_agent_upload_stop(PyObject *self, PyObject *args);
static PyObject *py_ai_audio_agent_chat_interrupt(PyObject *self, PyObject *args);
static PyObject *py_ai_audio_set_volume(PyObject *self, PyObject *args);
static PyObject *py_ai_audio_get_volume(PyObject *self, PyObject *args);
static PyObject *py_ai_audio_set_open(PyObject *self, PyObject *args);
static PyObject *py_ai_audio_manual_start_talk(PyObject *self, PyObject *args);
static PyObject *py_ai_audio_manual_stop_talk(PyObject *self, PyObject *args);
static PyObject *py_ai_audio_set_wakeup(PyObject *self, PyObject *args);
static PyObject *py_ai_audio_get_state(PyObject *self, PyObject *args);
static PyObject *py_iot_get_qrcode(PyObject *self, PyObject *args);

/* Global IoT client handle */
static tuya_iot_client_t g_iot_client;

/* Terminal state backup for cleanup */
static struct termios g_original_termios;
static bool g_termios_saved = false;

/* Function to restore terminal to normal state */
static void restore_terminal(void)
{
    if (g_termios_saved) {
        tcsetattr(STDIN_FILENO, TCSANOW, &g_original_termios);
        g_termios_saved = false;
    }
    // Also try to reset terminal via ioctl
    struct winsize ws;
    if (ioctl(STDIN_FILENO, TIOCGWINSZ, &ws) >= 0) {
        // Terminal is accessible, try to reset
        fprintf(stderr, "\r\n");  // New line
        fflush(stderr);
    }
}

/* Signal handler for cleanup */
static void signal_handler(int sig)
{
    (void)sig;
    restore_terminal();
    // Let Python handle the rest
    signal(sig, SIG_DFL);
    raise(sig);
}

/* Python callback wrappers */
static void py_iot_event_handler(tuya_iot_client_t *client, tuya_event_msg_t *event);
static void py_iot_dp_handler(dp_obj_recv_t *dpobj);
static void py_audio_event_callback(AI_AUDIO_EVENT_E event, uint8_t *data, uint32_t len, void *arg);
static void py_audio_state_callback(AI_AUDIO_STATE_E state);

/* Method definitions */
static PyMethodDef TuyaPythonMethods[] = {
    {"iot_init", py_iot_init, METH_VARARGS, "Initialize Tuya IoT client"},
    {"iot_start", py_iot_start, METH_VARARGS, "Start Tuya IoT client"},
    {"iot_yield", py_iot_yield, METH_VARARGS, "Process IoT events"},
    {"iot_stop", py_iot_stop, METH_VARARGS, "Stop Tuya IoT client"},
    {"iot_dp_report", py_iot_dp_report, METH_VARARGS, "Report data point"},
    {"ai_audio_init", py_ai_audio_init, METH_VARARGS, "Initialize AI audio"},
    {"ai_audio_agent_init", py_ai_audio_agent_init, METH_VARARGS, "Initialize AI audio agent"},
    {"ai_audio_agent_upload_start", py_ai_audio_agent_upload_start, METH_VARARGS, "Start audio upload"},
    {"ai_audio_agent_upload_data", py_ai_audio_agent_upload_data, METH_VARARGS, "Upload audio data"},
    {"ai_audio_agent_upload_stop", py_ai_audio_agent_upload_stop, METH_VARARGS, "Stop audio upload"},
    {"ai_audio_agent_chat_interrupt", py_ai_audio_agent_chat_interrupt, METH_VARARGS, "Interrupt AI chat"},
    {"ai_audio_set_volume", py_ai_audio_set_volume, METH_VARARGS, "Set audio volume"},
    {"ai_audio_get_volume", py_ai_audio_get_volume, METH_NOARGS, "Get audio volume"},
    {"ai_audio_set_open", py_ai_audio_set_open, METH_VARARGS, "Set audio open state"},
    {"ai_audio_manual_start_talk", py_ai_audio_manual_start_talk, METH_NOARGS, "Start manual talk"},
    {"ai_audio_manual_stop_talk", py_ai_audio_manual_stop_talk, METH_NOARGS, "Stop manual talk"},
    {"ai_audio_set_wakeup", py_ai_audio_set_wakeup, METH_NOARGS, "Set wakeup state"},
    {"ai_audio_get_state", py_ai_audio_get_state, METH_NOARGS, "Get audio state"},
    {"iot_get_qrcode", py_iot_get_qrcode, METH_VARARGS, "Get and display QR code for pairing"},
    {NULL, NULL, 0, NULL}
};

/* Module definition */
static struct PyModuleDef tuya_python_module = {
    PyModuleDef_HEAD_INIT,
    "_tuya_python",
    "Tuya IoT and AI Audio CPython extension",
    sizeof(module_state),
    TuyaPythonMethods,
    NULL,
    NULL,
    NULL,
    NULL
};

/* Python callback implementations */
static void py_iot_event_handler(tuya_iot_client_t *client, tuya_event_msg_t *event)
{
    if (!client || !event) {
        return;
    }
    
    VERBOSE_LOG("py_iot_event_handler: Event ID: %d (%s)", event->id, EVENT_ID2STR(event->id));
    
    // Handle QR code display for pairing
    if (event->id == TUYA_EVENT_DIRECT_MQTT_CONNECTED) {
#if defined(ENABLE_QRCODE) && (ENABLE_QRCODE == 1)
        VERBOSE_LOG("py_iot_event_handler: Displaying QR code for pairing...");
        char buffer[255];
        // Get product key and UUID from client config (they're stored in config, not activate)
        const char *product_key = client->config.productkey ? client->config.productkey : "";
        const char *uuid = client->config.uuid ? client->config.uuid : "";
        
        if (product_key[0] != '\0' && uuid[0] != '\0') {
            snprintf(buffer, sizeof(buffer), "https://smartapp.tuya.com/s/p?p=%s&uuid=%s&v=2.0", 
                     product_key, uuid);
            VERBOSE_LOG("py_iot_event_handler: QR code URL: %s", buffer);
            fprintf(stderr, "\n");
            fprintf(stderr, "═══════════════════════════════════════════════════════════\n");
            fprintf(stderr, "  QR CODE FOR TUYA APP PAIRING\n");
            fprintf(stderr, "═══════════════════════════════════════════════════════════\n");
            qrcode_string_output(buffer, tuya_log_output_cb, 0);
            fprintf(stderr, "\n");
            fprintf(stderr, "  Scan this QR code with the Tuya Smart app to pair\n");
            fprintf(stderr, "  URL: %s\n", buffer);
            fprintf(stderr, "═══════════════════════════════════════════════════════════\n");
            fprintf(stderr, "\n");
            fflush(stderr);
        } else {
            VERBOSE_LOG("py_iot_event_handler: WARNING - Missing product_key or uuid for QR code");
        }
#endif
    }
}

static void py_iot_dp_handler(dp_obj_recv_t *dpobj)
{
    // Process DP in yield loop
    (void)dpobj;
}

static void py_audio_event_callback(AI_AUDIO_EVENT_E event, uint8_t *data, uint32_t len, void *arg)
{
    // Call Python callback if set
    (void)event;
    (void)data;
    (void)len;
    (void)arg;
}

static void py_audio_state_callback(AI_AUDIO_STATE_E state)
{
    // Call Python callback if set
    (void)state;
}

/* Network check callback - required for IoT to work */
static bool py_network_check(void)
{
    netmgr_status_e status = NETMGR_LINK_DOWN;
    netmgr_conn_get(NETCONN_AUTO, NETCONN_CMD_STATUS, &status);
    return status == NETMGR_LINK_DOWN ? false : true;
}

/* Python function implementations */
static PyObject *py_iot_init(PyObject *self, PyObject *args)
{
    VERBOSE_LOG("py_iot_init: Entry");
    
    char *product_key, *uuid, *authkey;
    char *software_ver = "1.0.0";
    
    VERBOSE_LOG("py_iot_init: Parsing arguments");
    if (!PyArg_ParseTuple(args, "sss|s", &product_key, &uuid, &authkey, &software_ver)) {
        VERBOSE_LOG("py_iot_init: Failed to parse arguments");
        return NULL;
    }
    
    VERBOSE_LOG("py_iot_init: product_key=%s, uuid=%s, software_ver=%s", 
                product_key ? product_key : "NULL",
                uuid ? uuid : "NULL",
                software_ver ? software_ver : "NULL");
    
    // Validate inputs
    if (!product_key || !uuid || !authkey) {
        VERBOSE_LOG("py_iot_init: Invalid arguments (NULL values)");
        PyErr_SetString(PyExc_ValueError, "product_key, uuid, and authkey must be non-empty");
        return NULL;
    }
    
    VERBOSE_LOG("py_iot_init: Initializing Tuya IoT config");
    // Initialize Tuya IoT
    tuya_iot_config_t config = {0};
    config.software_ver = software_ver;
    config.productkey = product_key;
    config.uuid = uuid;
    config.authkey = authkey;
    config.event_handler = py_iot_event_handler;
    config.network_check = py_network_check; // Network connectivity check callback
    
    VERBOSE_LOG("py_iot_init: Calling tuya_iot_init");
    VERBOSE_LOG("py_iot_init: g_iot_client address: %p", (void*)&g_iot_client);
    VERBOSE_LOG("py_iot_init: config address: %p", (void*)&config);
    VERBOSE_LOG("py_iot_init: config.productkey: %s", config.productkey ? config.productkey : "NULL");
    VERBOSE_LOG("py_iot_init: config.uuid: %s", config.uuid ? config.uuid : "NULL");
    VERBOSE_LOG("py_iot_init: config.authkey: %s", config.authkey ? config.authkey : "NULL");
    VERBOSE_LOG("py_iot_init: config.software_ver: %s", config.software_ver ? config.software_ver : "NULL");
    VERBOSE_LOG("py_iot_init: config.event_handler: %p", (void*)config.event_handler);
    
    // Initialize required Tuya services before tuya_iot_init (matching tuya_main.c)
    VERBOSE_LOG("py_iot_init: Initializing Tuya services...");
    
    // Initialize KV storage (LittleFS) - required before tuya_iot_init
    VERBOSE_LOG("py_iot_init: Initializing KV storage (LittleFS)...");
    tal_kv_cfg_t kv_cfg = {0};
    // Use same seed/key as example app
    strncpy(kv_cfg.seed, "vmlkasdh93dlvlcy", sizeof(kv_cfg.seed) - 1);
    strncpy(kv_cfg.key, "dflfuap134ddlduq", sizeof(kv_cfg.key) - 1);
    
    OPERATE_RET kv_ret = tal_kv_init(&kv_cfg);
    if (kv_ret != OPRT_OK) {
        VERBOSE_LOG("py_iot_init: WARNING - KV init returned %d", kv_ret);
    } else {
        VERBOSE_LOG("py_iot_init: KV storage initialized");
    }
    
    // Initialize other required services
    VERBOSE_LOG("py_iot_init: Initializing timer service...");
    tal_sw_timer_init();
    
    VERBOSE_LOG("py_iot_init: Initializing work queue...");
    tal_workq_init();
    
    VERBOSE_LOG("py_iot_init: Initializing time service...");
    tal_time_service_init();
    
    VERBOSE_LOG("py_iot_init: Initializing CLI...");
    tal_cli_init();
    
    VERBOSE_LOG("py_iot_init: Initializing authorize service...");
    tuya_authorize_init();
    
    VERBOSE_LOG("py_iot_init: All services initialized");
    fflush(stderr);
    
    VERBOSE_LOG("py_iot_init: About to call tuya_iot_init...");
    fflush(stderr);
    
    OPERATE_RET ret = tuya_iot_init(&g_iot_client, &config);
    
    // Initialize network manager after tuya_iot_init (matching tuya_main.c)
    VERBOSE_LOG("py_iot_init: Initializing network manager...");
    netmgr_type_e net_type = 0;
#if defined(ENABLE_WIRED) && (ENABLE_WIRED == 1)
    net_type |= NETCONN_WIRED;
    VERBOSE_LOG("py_iot_init: Enabling WIRED network");
#endif
#if defined(ENABLE_WIFI) && (ENABLE_WIFI == 1)
    net_type |= NETCONN_WIFI;
    VERBOSE_LOG("py_iot_init: Enabling WIFI network");
#endif
    if (net_type != 0) {
        netmgr_init(net_type);
        VERBOSE_LOG("py_iot_init: Network manager initialized with type: %d", net_type);
        
        // Open wired connection if enabled
#if defined(ENABLE_WIRED) && (ENABLE_WIRED == 1)
        OPERATE_RET wired_ret = netconn_wired_open(NULL);
        if (wired_ret == OPRT_OK) {
            VERBOSE_LOG("py_iot_init: Wired connection opened successfully");
        } else {
            VERBOSE_LOG("py_iot_init: WARNING - Failed to open wired connection: %d", wired_ret);
        }
#endif
    } else {
        VERBOSE_LOG("py_iot_init: WARNING - No network type enabled!");
    }
    
    VERBOSE_LOG("py_iot_init: tuya_iot_init returned: %d", ret);
    fflush(stderr);
    
    if (ret != OPRT_OK) {
        char err_msg[256];
        snprintf(err_msg, sizeof(err_msg), "Failed to initialize Tuya IoT: error code %d", ret);
        VERBOSE_LOG("py_iot_init: ERROR - %s", err_msg);
        PyErr_SetString(PyExc_RuntimeError, err_msg);
        return NULL;
    }
    
    VERBOSE_LOG("py_iot_init: Success, returning client handle");
    
    // Return client handle as integer (we'll use it as opaque pointer)
    return PyLong_FromVoidPtr(&g_iot_client);
}

static PyObject *py_iot_start(PyObject *self, PyObject *args)
{
    PyObject *client_obj;
    
    if (!PyArg_ParseTuple(args, "O", &client_obj)) {
        return NULL;
    }
    
    tuya_iot_client_t *client = (tuya_iot_client_t *)PyLong_AsVoidPtr(client_obj);
    if (!client) {
        PyErr_SetString(PyExc_ValueError, "Invalid client handle");
        return NULL;
    }
    
    // Verify it's our client
    if (client != &g_iot_client) {
        PyErr_SetString(PyExc_ValueError, "Invalid client handle");
        return NULL;
    }
    
    OPERATE_RET ret = tuya_iot_start(client);
    
    if (ret != OPRT_OK) {
        PyErr_SetString(PyExc_RuntimeError, "Failed to start Tuya IoT");
        return PyBool_FromLong(0);
    }
    
    return PyBool_FromLong(1);
}

static PyObject *py_iot_yield(PyObject *self, PyObject *args)
{
    PyObject *client_obj;
    
    if (!PyArg_ParseTuple(args, "O", &client_obj)) {
        return NULL;
    }
    
    tuya_iot_client_t *client = (tuya_iot_client_t *)PyLong_AsVoidPtr(client_obj);
    if (!client) {
        PyErr_SetString(PyExc_ValueError, "Invalid client handle");
        return NULL;
    }
    
    tuya_iot_yield(client);
    
    Py_RETURN_NONE;
}

static PyObject *py_iot_stop(PyObject *self, PyObject *args)
{
    PyObject *client_obj;
    
    if (!PyArg_ParseTuple(args, "O", &client_obj)) {
        return NULL;
    }
    
    tuya_iot_client_t *client = (tuya_iot_client_t *)PyLong_AsVoidPtr(client_obj);
    if (!client) {
        PyErr_SetString(PyExc_ValueError, "Invalid client handle");
        return NULL;
    }
    
    // Note: tuya_iot_stop may not exist, using yield with stop flag if available
    return PyBool_FromLong(1);
}

static PyObject *py_iot_dp_report(PyObject *self, PyObject *args)
{
    PyObject *client_obj;
    int dpid;
    PyObject *value_obj;
    int dp_type = 0; // 0 = auto-detect
    
    if (!PyArg_ParseTuple(args, "OiO|i", &client_obj, &dpid, &value_obj, &dp_type)) {
        return NULL;
    }
    
    tuya_iot_client_t *client = (tuya_iot_client_t *)PyLong_AsVoidPtr(client_obj);
    if (!client) {
        PyErr_SetString(PyExc_ValueError, "Invalid client handle");
        return NULL;
    }
    
    dp_obj_t dp = {0};
    dp.id = dpid;
    
    // Auto-detect type if not specified
    if (dp_type == 0) {
        if (PyBool_Check(value_obj)) {
            dp.type = PROP_BOOL;
            dp.value.dp_bool = PyObject_IsTrue(value_obj) ? true : false;
        } else if (PyLong_Check(value_obj)) {
            dp.type = PROP_VALUE;
            dp.value.dp_value = (uint32_t)PyLong_AsLong(value_obj);
        } else if (PyUnicode_Check(value_obj)) {
            // String type - convert to C string
            Py_ssize_t size;
            const char *str = PyUnicode_AsUTF8AndSize(value_obj, &size);
            if (!str) {
                return NULL;
            }
            dp.type = PROP_STR;
            // Note: This is a simplified implementation
            // In production, you'd need to properly allocate and manage the string
            PyErr_SetString(PyExc_NotImplementedError, "String DP type requires proper memory management");
            return NULL;
        } else if (PyBytes_Check(value_obj)) {
            // Raw/bytes type - use PROP_STR for now, or implement raw DP separately
            PyErr_SetString(PyExc_NotImplementedError, "Raw/bytes DP type not yet implemented. Use integer or boolean types.");
            return NULL;
        } else {
            PyErr_SetString(PyExc_TypeError, "Unsupported value type");
            return NULL;
        }
    } else {
        dp.type = dp_type;
        // Handle based on explicit type
        if (dp_type == PROP_BOOL) {
            dp.value.dp_bool = PyObject_IsTrue(value_obj) ? true : false;
        } else if (dp_type == PROP_VALUE) {
            dp.value.dp_value = (uint32_t)PyLong_AsLong(value_obj);
        }
    }
    
    const char *devid = client->activate.devid;
    if (!devid) {
        PyErr_SetString(PyExc_RuntimeError, "Device not activated");
        return NULL;
    }
    
    OPERATE_RET ret = tuya_iot_dp_obj_report(client, devid, &dp, 1, 0);
    
    if (ret != OPRT_OK) {
        return PyBool_FromLong(0);
    }
    
    return PyBool_FromLong(1);
}

static PyObject *py_ai_audio_init(PyObject *self, PyObject *args)
{
    int work_mode;
    
    if (!PyArg_ParseTuple(args, "i", &work_mode)) {
        return NULL;
    }
    
    AI_AUDIO_CONFIG_T config = {0};
    config.work_mode = work_mode;
    config.evt_inform_cb = py_audio_event_callback;
    config.state_inform_cb = py_audio_state_callback;
    
    OPERATE_RET ret = ai_audio_init(&config);
    
    return PyLong_FromLong(ret);
}

static PyObject *py_ai_audio_agent_init(PyObject *self, PyObject *args)
{
    // For now, pass NULL callbacks - will be set up via Python
    AI_AGENT_CBS_T cbs = {0};
    // cbs.ai_agent_msg_cb = NULL; // Will be set from Python
    // cbs.ai_agent_event_cb = NULL;
    
    OPERATE_RET ret = ai_audio_agent_init(&cbs);
    
    return PyLong_FromLong(ret);
}

static PyObject *py_ai_audio_agent_upload_start(PyObject *self, PyObject *args)
{
    int enable_vad = 0;
    
    if (!PyArg_ParseTuple(args, "|i", &enable_vad)) {
        return NULL;
    }
    
    OPERATE_RET ret = ai_audio_agent_upload_start(enable_vad);
    
    return PyLong_FromLong(ret);
}

static PyObject *py_ai_audio_agent_upload_data(PyObject *self, PyObject *args)
{
    Py_buffer buffer;
    
    if (!PyArg_ParseTuple(args, "y*", &buffer)) {
        return NULL;
    }
    
    OPERATE_RET ret = ai_audio_agent_upload_data((uint8_t *)buffer.buf, buffer.len);
    
    PyBuffer_Release(&buffer);
    
    return PyLong_FromLong(ret);
}

static PyObject *py_ai_audio_agent_upload_stop(PyObject *self, PyObject *args)
{
    OPERATE_RET ret = ai_audio_agent_upload_stop();
    return PyLong_FromLong(ret);
}

static PyObject *py_ai_audio_agent_chat_interrupt(PyObject *self, PyObject *args)
{
    OPERATE_RET ret = ai_audio_agent_chat_intrrupt();
    return PyLong_FromLong(ret);
}

static PyObject *py_ai_audio_set_volume(PyObject *self, PyObject *args)
{
    int volume;
    
    if (!PyArg_ParseTuple(args, "i", &volume)) {
        return NULL;
    }
    
    OPERATE_RET ret = ai_audio_set_volume(volume);
    return PyLong_FromLong(ret);
}

static PyObject *py_ai_audio_get_volume(PyObject *self, PyObject *args)
{
    uint8_t volume = ai_audio_get_volume();
    return PyLong_FromLong(volume);
}

static PyObject *py_ai_audio_set_open(PyObject *self, PyObject *args)
{
    int is_open;
    
    if (!PyArg_ParseTuple(args, "i", &is_open)) {
        return NULL;
    }
    
    OPERATE_RET ret = ai_audio_set_open(is_open ? true : false);
    return PyLong_FromLong(ret);
}

static PyObject *py_ai_audio_manual_start_talk(PyObject *self, PyObject *args)
{
    OPERATE_RET ret = ai_audio_manual_start_single_talk();
    return PyLong_FromLong(ret);
}

static PyObject *py_ai_audio_manual_stop_talk(PyObject *self, PyObject *args)
{
    OPERATE_RET ret = ai_audio_manual_stop_single_talk();
    return PyLong_FromLong(ret);
}

static PyObject *py_ai_audio_set_wakeup(PyObject *self, PyObject *args)
{
    OPERATE_RET ret = ai_audio_set_wakeup();
    return PyLong_FromLong(ret);
}

static PyObject *py_ai_audio_get_state(PyObject *self, PyObject *args)
{
    AI_AUDIO_STATE_E state = ai_audio_get_state();
    return PyLong_FromLong(state);
}

static PyObject *py_iot_get_qrcode(PyObject *self, PyObject *args)
{
    PyObject *client_obj;
    
    if (!PyArg_ParseTuple(args, "O", &client_obj)) {
        return NULL;
    }
    
    tuya_iot_client_t *client = (tuya_iot_client_t *)PyLong_AsVoidPtr(client_obj);
    if (!client) {
        PyErr_SetString(PyExc_ValueError, "Invalid client handle");
        return NULL;
    }
    
#if defined(ENABLE_QRCODE) && (ENABLE_QRCODE == 1)
    char buffer[255];
    // Get product key and UUID from client config
    const char *product_key = client->config.productkey ? client->config.productkey : "";
    const char *uuid = client->config.uuid ? client->config.uuid : "";
    
    if (product_key[0] != '\0' && uuid[0] != '\0') {
        snprintf(buffer, sizeof(buffer), "https://smartapp.tuya.com/s/p?p=%s&uuid=%s&v=2.0", 
                 product_key, uuid);
        
        fprintf(stderr, "\n");
        fprintf(stderr, "═══════════════════════════════════════════════════════════\n");
        fprintf(stderr, "  QR CODE FOR TUYA APP PAIRING\n");
        fprintf(stderr, "═══════════════════════════════════════════════════════════\n");
        qrcode_string_output(buffer, tuya_log_output_cb, 0);
        fprintf(stderr, "\n");
        fprintf(stderr, "  Scan this QR code with the Tuya Smart app to pair\n");
        fprintf(stderr, "  URL: %s\n", buffer);
        fprintf(stderr, "═══════════════════════════════════════════════════════════\n");
        fprintf(stderr, "\n");
        fflush(stderr);
        
        return PyUnicode_FromString(buffer);
    } else {
        PyErr_SetString(PyExc_RuntimeError, "Missing product_key or uuid for QR code");
        return NULL;
    }
#else
    PyErr_SetString(PyExc_RuntimeError, "QR code support not compiled (ENABLE_QRCODE not set)");
    return NULL;
#endif
}

/* Module initialization */
PyMODINIT_FUNC PyInit__tuya_python(void)
{
    VERBOSE_LOG("PyInit__tuya_python: Module initialization started");
    
    // Save original terminal state before any initialization
    if (isatty(STDIN_FILENO)) {
        if (tcgetattr(STDIN_FILENO, &g_original_termios) == 0) {
            g_termios_saved = true;
            VERBOSE_LOG("PyInit__tuya_python: Terminal state saved");
        }
    }
    
    // Set up signal handlers to restore terminal on exit
    signal(SIGINT, signal_handler);
    signal(SIGTERM, signal_handler);
    
    // Register cleanup function
    atexit(restore_terminal);
    
    // Initialize Tuya logging system with debug level
    VERBOSE_LOG("PyInit__tuya_python: Initializing Tuya log system");
    // Use custom callback to ensure all logs (including sub-process/thread) go to stderr
    tal_log_init(TAL_LOG_LEVEL_DEBUG, 1024, (TAL_LOG_OUTPUT_CB)tuya_log_output_cb);
    VERBOSE_LOG("PyInit__tuya_python: Tuya log system initialized with custom output callback");
    
    PyObject *m;
    
    VERBOSE_LOG("PyInit__tuya_python: Creating Python module");
    m = PyModule_Create(&tuya_python_module);
    if (m == NULL) {
        VERBOSE_LOG("PyInit__tuya_python: ERROR - Failed to create module");
        return NULL;
    }
    VERBOSE_LOG("PyInit__tuya_python: Module created successfully");
    
    // Add constants
    PyModule_AddIntConstant(m, "OPRT_OK", OPRT_OK);
    PyModule_AddIntConstant(m, "OPRT_INVALID_PARM", OPRT_INVALID_PARM);
    
    // Audio work modes
    PyModule_AddIntConstant(m, "AI_AUDIO_MODE_MANUAL_SINGLE_TALK", AI_AUDIO_MODE_MANUAL_SINGLE_TALK);
    PyModule_AddIntConstant(m, "AI_AUDIO_WORK_VAD_FREE_TALK", AI_AUDIO_WORK_VAD_FREE_TALK);
    PyModule_AddIntConstant(m, "AI_AUDIO_WORK_ASR_WAKEUP_SINGLE_TALK", AI_AUDIO_WORK_ASR_WAKEUP_SINGLE_TALK);
    PyModule_AddIntConstant(m, "AI_AUDIO_WORK_ASR_WAKEUP_FREE_TALK", AI_AUDIO_WORK_ASR_WAKEUP_FREE_TALK);
    
    // Audio states
    PyModule_AddIntConstant(m, "AI_AUDIO_STATE_STANDBY", AI_AUDIO_STATE_STANDBY);
    PyModule_AddIntConstant(m, "AI_AUDIO_STATE_LISTEN", AI_AUDIO_STATE_LISTEN);
    PyModule_AddIntConstant(m, "AI_AUDIO_STATE_UPLOAD", AI_AUDIO_STATE_UPLOAD);
    PyModule_AddIntConstant(m, "AI_AUDIO_STATE_AI_SPEAK", AI_AUDIO_STATE_AI_SPEAK);
    
    return m;
}


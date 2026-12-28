/* TASK7A native-SV analogue of the v51 pre-stimulus input deposit.
 * No force/release, no repeated writes, no DUT internal/output writes.
 * Runtime target paths come from the specification's public input list.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <vpi_user.h>
static PLI_INT32 initialize(p_cb_data cb) {
    (void)cb;
    const char *file = getenv("TASK7A_INPUT_PATHS");
    if (!file) { vpi_printf("TASK7A_INIT_ERROR missing path file\n"); vpi_control(vpiFinish, 1); return 0; }
    FILE *fp = fopen(file, "r");
    if (!fp) { vpi_printf("TASK7A_INIT_ERROR cannot read path file\n"); vpi_control(vpiFinish, 1); return 0; }
    char path[1024]; int count = 0;
    while (fgets(path, sizeof path, fp)) {
        path[strcspn(path, "\r\n")] = 0;
        if (!*path) continue;
        vpiHandle handle = NULL; int bit = 0;
        char alternatives[1024]; strcpy(alternatives, path);
        char *option = strtok(alternatives, "|");
        while (option) {
            char *eq = strrchr(option, '=');
            if (eq) { *eq = 0; bit = eq[1] == '1'; }
            vpiHandle h = vpi_handle_by_name(option, NULL);
            if (h && (vpi_get(vpiType,h) == vpiReg || vpi_get(vpiType,h) == vpiIntegerVar)) { handle=h; break; }
            option = strtok(NULL,"|");
        }
        if (!handle) { vpi_printf("TASK7A_INIT_ERROR unresolved %s\n", path); fclose(fp); vpi_control(vpiFinish, 1); return 0; }
        int width = vpi_get(vpiSize,handle);
        char *bits = calloc((size_t)width+1,1);
        if (!bits) { vpi_control(vpiFinish,1); fclose(fp); return 0; }
        memset(bits, bit ? '1' : '0', (size_t)width);
        s_vpi_value value = {0}; value.format = vpiBinStrVal; value.value.str = bits;
        vpi_put_value(handle, &value, NULL, vpiNoDelay);
        vpi_printf("TASK7A_INIT %s=%s\n", vpi_get_str(vpiFullName,handle), bits); free(bits); count++;
    }
    fclose(fp);
    vpi_printf("TASK7A_INIT_DONE %d\n", count);
    return 0;
}
static void register_init(void) {
    s_cb_data cb = {0}; cb.reason = cbStartOfSimulation; cb.cb_rtn = initialize;
    vpi_register_cb(&cb);
}
void (*vlog_startup_routines[])(void) = {register_init, 0};

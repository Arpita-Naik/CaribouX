#include <slurm/spank.h>

SPANK_PLUGIN(time_limit_spank, 1);

int slurm_spank_init(spank_t sp, int ac, char **av)
{
    slurm_info("Custom SPANK plugin loaded successfully");
    return ESPANK_SUCCESS;
}

#!/bin/bash
# preview round, 1000 px, day and night, changed views first
cd "$(dirname "$0")"
N="${*:-hk_tst_promenade hk_kwun_tong hk_sha_tin gz_canton_tower mo_peninsula sz_luohu sz_north_station mo_cotai hk_west_kowloon hk_che_kung_viaduct hk_causeway_bay fs_zumiao sz_xiasha gz_shamian pr_humen_bridge hk_mongkok hk_peak hk_north_point hk_kwai_chung hk_tsing_ma sz_lianhuashan sz_futian_aerial sz_houhai gz_haixinsha gz_pazhou gz_tianhe pr_shenzhong_bridge zh_fishponds}"
for n in $N; do nice -n 10 ./run.sh -w 1000 -l both -d 8 -n 16 $n; done

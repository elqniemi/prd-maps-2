"""Hong Kong landmarks backed by official LandsD 3D models: slug | zh | en | published architectural height (m) | OSM footprint keys (select the models + the replaced footprints) and @lon,lat,radius circles"""
S = '''
hk_2ifc|國際金融中心二期|Two International Finance Centre|415.8|w25589595
hk_1ifc|國際金融中心一期|One International Finance Centre|210|w148554945
hk_ifc_mall|國際金融中心商場|IFC Mall|30|r13849938
hk_four_seasons|香港四季酒店|Four Seasons Hotel & Place|205|w148554935 w148554936
hk_icc|環球貿易廣場|International Commerce Centre|484|w25590249
hk_boc_tower|中銀大廈|Bank of China Tower|367.4|w25604760
hk_hsbc|滙豐總行大廈|HSBC Main Building|178.8|w295407347
hk_standard_chartered|渣打銀行大廈|Standard Chartered Bank Building|185.5|w107303478
hk_cheung_kong_center|長江集團中心|Cheung Kong Center|283|@114.16054,22.27954,38 @114.16010,22.27935,20
hk_cheung_kong_center_ii|長江集團中心二期|Cheung Kong Center II|205|w1272960455
hk_the_henderson|美利道2號|The Henderson|190|w26434768
hk_central_plaza|中環廣場|Central Plaza|373.9|w27087018
hk_hkcec|香港會議展覽中心|Hong Kong Convention and Exhibition Centre|60|w754002052 w754002042
hk_jardine_house|怡和大廈|Jardine House|178.5|w42293714
hk_hopewell_centre|合和中心|Hopewell Centre|216|w88391069 w1381061198
hk_hopewell_centre_ii|合和中心二期|Hopewell Centre II|213|r19022421
hk_the_center|中環中心|The Center|346|w148228888
hk_lippo_centre|力寶中心|Lippo Centre|186|w107336260 w107336263 w47174644
hk_pacific_place|太古廣場|Pacific Place|213|w41498695 w41498759 w41498860 w41499014 w41498903
hk_citic_tower|中信大廈|CITIC Tower|126|@114.16716,22.28064,45
hk_tamar_cgo|政府總部|Central Government Complex, Tamar|130|w918333902
hk_legco|立法會綜合大樓|Legislative Council Complex|55|w925188472
hk_pla_hq|中國人民解放軍駐香港部隊大廈|PLA Hong Kong Building|113|@114.1641,22.2817,45
hk_city_hall|香港大會堂|Hong Kong City Hall|50|@114.1617,22.2824,75
hk_cfa|終審法院大樓|Court of Final Appeal|40|w42293414
hk_observation_wheel|香港摩天輪|Hong Kong Observation Wheel|60|@114.1616,22.2850,30
hk_central_piers|中環碼頭|Central Ferry Piers|14|w44573967 w44574053 w44574055 w44574066 w44574108 w1240365459
hk_star_ferry_central|中環天星碼頭|Central Star Ferry Pier|32|w1483823682 w1483823685
hk_exchange_square|交易廣場|Exchange Square|188|w32530560 w148554950 w148554953 w26434739
hk_cosco_tower|中遠大廈|COSCO Tower|228|w148228836 w148228839
hk_shun_tak_centre|信德中心|Shun Tak Centre|161|r14937822
hk_peak_tower|凌霄閣|The Peak Tower|42|w143716612
hk_times_square|時代廣場|Times Square|194|w26469269
hk_hysan_place|希慎廣場|Hysan Place|204|w755914808
hk_lee_garden_one|利園一期|Lee Garden One|240|w1424342883
hk_sogo|崇光百貨|SOGO Causeway Bay|94|@114.1842,22.2803,30
hk_world_trade_centre|世界貿易中心|World Trade Centre (wwwtc)|140|r19456337
hk_one_island_east|港島東中心|One Island East|298.4|w100457821
hk_two_taikoo_place|太古坊二座|Two Taikoo Place|195|@114.21220,22.28655,35
hk_one_taikoo_place|太古坊一座|One Taikoo Place|228|@114.21275,22.28756,38
hk_oxford_house|濠豐大廈|Oxford House|165|w100652768
hk_harbourfront|海濱廣場|One & Two Harbourfront|110|w151401235 w151401236
hk_k11_musea|K11 MUSEA|K11 MUSEA|45|w1044263638
hk_k11_atelier|維港文化匯 K11 ATELIER|K11 Atelier, Victoria Dockside|284|w668219664
hk_k11_artus|K11 ARTUS|K11 ARTUS|96|w693489169
hk_masterpiece|名鑄|The Masterpiece|261|w124697429 r8082899
hk_cultural_centre|香港文化中心|Hong Kong Cultural Centre|52|w37664345
hk_clock_tower|前九廣鐵路鐘樓|Former KCR Clock Tower|51|@114.1696,22.2936,16
hk_space_museum|香港太空館|Hong Kong Space Museum|25|@114.1719,22.2943,42
hk_museum_of_art|香港藝術館|Hong Kong Museum of Art|35|@114.1722,22.2935,40
hk_peninsula|半島酒店|The Peninsula Hong Kong|130|@114.1719,22.2951,45
hk_one_peking|北京道一號|One Peking|160|@114.16980,22.29600,34
hk_star_ferry_tst|尖沙咀天星碼頭|Tsim Sha Tsui Star Ferry Pier|15|r14941145
hk_ocean_terminal|海運大廈|Ocean Terminal|25|w112453139
hk_harbour_city|海港城|Gateway Towers, Harbour City|140|r19760571 w1443753403
hk_union_square|Union Square|Union Square towers|270|w25608721 w200726114 w25608839 w1415166820 @114.1626,22.3034,60 @114.1626,22.3050,50 @114.1592,22.3044,60
hk_west_kowloon_station|香港西九龍站|Hong Kong West Kowloon Station|35|@114.1655,22.3040,120
hk_m_plus|M+博物館|M+|87|w549702815
hk_palace_museum|香港故宮文化博物館|Hong Kong Palace Museum|40|w640750810
hk_xiqu_centre|戲曲中心|Xiqu Centre|32|w545997140
hk_coliseum|香港體育館|Hong Kong Coliseum|41|r19130615
hk_langham_place|朗豪坊|Langham Place|255|@114.1686,22.3183,75
hk_kai_tak_stadium|啟德主場館|Kai Tak Stadium|60|w609099609
hk_kai_tak_arena|啟德體藝館|Kai Tak Arena|35|w1339751141
hk_kai_tak_cruise_terminal|啟德郵輪碼頭|Kai Tak Cruise Terminal|30|w209720470
hk_airport_t1|香港國際機場一號客運大樓|HKIA Terminal 1|45|w772085062
hk_airport_t2|香港國際機場二號客運大樓|HKIA Terminal 2|40|w1204348925
hk_airport_t1s|T1衛星客運廊|HKIA T1 Satellite Concourse|20|w155502514
hk_airport_midfield|中場客運廊|HKIA Midfield Concourse|28|w393009711
hk_skypier|海天客運碼頭|SkyPier Terminal|13.9|w181594810
hk_asiaworld_expo|亞洲國際博覽館|AsiaWorld-Expo|38|w23398992
hk_11skies|11 SKIES|11 SKIES|66|@113.9408,22.3180,180
hk_big_buddha|天壇大佛|Tian Tan Buddha|34|w45659816
hk_po_lin|寶蓮禪寺|Po Lin Monastery|25|r7157639
hk_disney_castle|奇妙夢想城堡|Castle of Magical Dreams|51|@114.0406,22.3125,60
hk_ocean_park_tower|海洋公園摩天塔|Ocean Park Tower|72|w92241278
hk_nina_tower|如心廣場|Nina Tower|318.8|w112284860 @114.1125,22.3686,60 #6-SE-20D:B297432547701063A0
hk_festival_walk|又一城|Festival Walk|45|w26448717
hk_hku_main|香港大學本部大樓|HKU Main Building|32|@114.1378,22.2841,45
hk_cuhk_mall|香港中文大學百萬大道|CUHK University Library & Mall|40|@114.2057,22.4194,150
hk_hkust|香港科技大學|HKUST Academic Building|40|@114.2645,22.3370,140
hk_chi_lin|志蓮淨苑|Chi Lin Nunnery|20|w109743814
hk_wong_tai_sin|黃大仙祠|Wong Tai Sin Temple|18|w264462808
hk_happy_valley|跑馬地馬場|Happy Valley Racecourse|60|r8049451
hk_sha_tin_racecourse|沙田馬場|Sha Tin Racecourse|50|w775258668 w136538642 @114.2050,22.4010,140
hk_stadium|香港大球場|Hong Kong Stadium|52|w230843881
hk_kao_auditorium|高錕會議中心|Charles K. Kao Auditorium (Golden Egg)|15|w135716424
hk_highcliff|曉廬|Highcliff|252.4|w65257714
hk_the_summit|嘉雲臺|The Summit|217|@114.18370,22.26560,30
hk_champion_icbc|花園道三號|Three Garden Road (Champion & ICBC Towers)|205|w85320726 w107497693
hk_aia_central|友邦金融中心|AIA Central|185|w107324767
hk_far_east_finance|遠東金融中心|Far East Finance Centre|195|w107336261 w47174645
hk_admiralty_centre|海富中心|Admiralty Centre|126|w107336259 w107336262 w47117859
hk_boa_tower|美國銀行中心|Bank of America Tower|146|r17045256
hk_entertainment_building|娛樂行|Entertainment Building|172|w233135905
hk_three_pacific_place|太古廣場三座|Three Pacific Place|182|w88391081
hk_convention_plaza|會展廣場|Convention Plaza, Grand Hyatt & Renaissance|181|w107497689 w107497692 w107497699 w107497707
hk_great_eagle_harbour|鷹君中心・海港中心|Great Eagle Centre & Harbour Centre|146|r18183385 r18183384
hk_china_resources|華潤大廈|China Resources Building|178|w107497701
hk_sun_hung_kai_centre|新鴻基中心|Sun Hung Kai Centre|215|w107497703
hk_government_towers|灣仔政府大樓|Revenue, Immigration & Wanchai Towers|180|w27087037 w27087041 w510722228
hk_chater_alexandra_princes|遮打大廈・歷山大廈・太子大廈|Chater House, Alexandra House & Prince's Building|137|w42293731 w42293759 w107324768
hk_mandarin_oriental|文華東方酒店|Mandarin Oriental|95|@114.1594,22.2819,28
hk_star_house|星光行|Star House|75|@114.1690,22.2946,40
hk_apm_mt5|創紀之城五期|apm / Millennium City 5|192|@114.22515,22.31228,45
hk_peak_galleria|山頂廣場|The Peak Galleria|30|w156335591
hk_tsing_ma_bridge|青馬大橋|Tsing Ma Bridge|206|#10-NE-3A:I254702348107063A0 #10-NE-2D:I244492317107063A0 #10-NE-3B:I262852372407063A0 #10-NE-3B:I265182382507063A0 #10-NE-3B:I265212378807063A0 #10-NE-3B:I265302379107063A0 #10-NE-2D:B250222334201063A0 #10-NE-2D:B250112338101063A0 #10-NE-3B:B263422373701063A0 #10-NE-3B:B263302377501063A0
hk_kap_shui_mun_bridge|汲水門大橋|Kap Shui Mun Bridge|150|#10-NE-1D:I234112253402063A0 #10-NE-2C:I239782282707063A0 #10-NE-1D:B239562289601063A0 #10-NE-1D:B239312293101063A0 #10-NE-6B:B236032264901063A0 #10-NE-6B:B235792268401063A0
hk_ting_kau_bridge|汀九橋|Ting Kau Bridge|194|#6-SE-23B:I259872443407063A0 #6-SE-23D:I264422423007063A0 #6-SE-23D:I264362427703063A0 #6-SE-18C:B260722538701063A0 #6-SE-23B:B262702498501063A0 #6-SE-23D:B264802455801063A0
hk_stonecutters_bridge|昂船洲大橋|Stonecutters Bridge|298|#11-NW-11C:I296272022407063A0 #11-NW-16B:I308572011907063A0 #10-NE-10C:I291442157307063A0 #10-NE-10C:I291342153207063A0 #10-NE-15B:I292932148907063A0 #10-NE-15B:I294322139707063A0 #11-NW-11C:B306502042501063A0 #10-NE-15B:B298652107401063A0
'''
def sites():
    for l in S.strip().split('\n'):
        a = l.split('|'); ks = a[4].split(); yield dict(slug=a[0], zh=a[1], en=a[2], h=float(a[3]), osm=[k for k in ks if k[0] in 'wr'], circ=[tuple(map(float, k[1:].split(','))) for k in ks if k[0] == '@'], ids=[tuple(k[1:].split(':')) for k in ks if k[0] == '#'])

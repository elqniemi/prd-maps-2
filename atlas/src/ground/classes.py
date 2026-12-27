"""Area / line class enumeration with suggested RGB (sRGB). pr = draw priority (low first)."""
AR={ # id:(name,rgb,pr)
1:('park',(176,206,150),40),2:('golf course',(158,200,132),41),3:('golf fairway/green/tee',(140,196,112),60),4:('golf bunker',(236,224,186),62),5:('grass pitch',(110,170,92),64),6:('hard court',(88,132,150),65),
7:('running track',(178,82,62),63),8:('swimming pool',(92,190,220),72),9:('parking',(186,186,188),50),10:('plaza / pedestrian area',(214,206,196),52),11:('pier / jetty deck',(196,190,180),80),12:('beach / sand',(238,224,184),30),
13:('bare rock / scree',(182,172,160),31),14:('runway',(92,94,98),70),15:('taxiway',(120,122,126),68),16:('apron',(176,178,180),66),17:('helipad',(150,152,156),71),18:('quarry',(196,176,150),22),19:('cemetery',(188,196,168),42),
20:('container / port yard',(178,170,166),24),21:('solar farm',(52,66,104),58),22:('aquaculture pond',(134,170,170),34),23:('river',(120,164,190),36),24:('lake / reservoir / pond',(108,158,186),37),25:('canal / dock basin',(116,158,180),36),
26:('wetland / mangrove',(132,160,118),33),27:('tidal flat',(196,186,160),32),28:('woodland',(98,138,84),20),29:('scrub / heath',(146,168,112),21),30:('grass / meadow',(168,198,132),26),31:('farmland',(200,208,146),14),32:('orchard / nursery',(150,184,110),15),
33:('greenhouse horticulture',(218,226,222),16),34:('residential land',(222,214,204),10),35:('industrial land',(210,204,208),10),36:('commercial land',(224,206,204),11),37:('school / campus',(226,216,190),43),38:('hospital grounds',(228,204,200),43),
39:('construction / brownfield',(206,188,162),23),40:('military land',(196,196,176),12),41:('railway land',(188,184,180),25),42:('dam',(170,166,158),74),43:('breakwater / groyne',(160,154,146),75),44:('bridge deck area',(190,188,186),82),45:('substation / utility',(190,188,196),46),
46:('water treatment basin',(120,150,150),67),47:('storage tank',(228,228,226),84),48:('playground',(222,176,130),61),49:('stadium / sports centre grounds',(196,206,176),44),50:('aerodrome grounds',(190,204,160),18),51:('railway platform',(206,202,196),81),
52:('theme park',(214,204,160),39),53:('religious grounds',(214,196,170),45),54:('village land',(214,204,188),11),55:('road area',(168,168,170),56),56:('fountain',(130,196,216),73),57:('flowerbed / garden',(150,190,120),59),58:('traffic island',(170,186,150),57),59:('caravan / market ground',(214,196,184),47),
60:('dike ground of a fish farm',(183,179,138),33),61:('yard among water',(203,197,186),38),62:('verge of a road between ponds',(183,179,138),37)}   # dry: the renderer puts them above the 10 m water raster (ponds.py)
LN={ # id:(name,rgb,default width oneway, two-way)
1:('motorway',(232,150,86),15,24),2:('trunk',(240,176,104),12.5,20),3:('primary',(246,206,130),11.5,16),4:('secondary',(250,226,160),9,12),5:('tertiary',(250,244,214),7.5,9.5),6:('residential / unclassified',(246,246,244),6,7),7:('service road',(236,236,234),4.5,5),
8:('pedestrian / living street',(226,218,208),6,6),9:('track',(196,176,140),3,3),10:('footway',(214,200,180),2,2),11:('path / hiking trail',(176,148,108),1.4,1.4),12:('steps',(198,170,150),2.2,2.2),13:('cycleway',(170,190,206),2.6,2.6),
14:('motorway link',(236,168,108),8,11),15:('trunk link',(242,190,128),7.5,10),16:('primary/secondary/tertiary link',(248,220,156),7,9),17:('busway',(214,160,150),7,7.5),18:('road under construction',(206,190,170),10,12),19:('raceway',(110,110,114),12,12),
20:('taxiway',(120,122,126),23,23),21:('runway',(92,94,98),60,60),22:('railway main line',(96,92,92),3.2,3.2),23:('railway yard / siding / industrial',(120,116,112),3.0,3.0),24:('high-speed railway (rail module)',(80,84,100),3.4,3.4),25:('metro / light rail / tram / monorail (rail module)',(100,96,120),3.0,3.0),
26:('disused / abandoned railway',(150,140,128),2.6,2.6),27:('funicular / miniature railway',(140,90,70),2.0,2.0),28:('railway under construction',(150,146,150),3.2,3.2),30:('river centreline',(120,164,190),30,30),31:('canal',(116,158,180),14,14),32:('stream',(126,170,196),2.5,2.5),33:('drain / ditch',(130,160,170),2.5,2.5),
34:('ferry route',(70,110,160),0,0),35:('power line',(110,110,116),0.6,0.6),36:('aerialway',(90,90,100),1.0,1.0),37:('pier (line)',(196,190,180),4,4),38:('breakwater / groyne (line)',(160,154,146),7,7),39:('embankment / dyke',(170,176,146),6,6),40:('retaining / city wall',(150,142,132),1.2,1.2),
41:('wall / fence / hedge',(170,166,158),0.4,0.4),42:('cliff',(140,130,118),2,2),43:('tree row',(98,138,84),6,6),44:('pipeline',(170,170,176),1.2,1.2),45:('dam / weir (line)',(170,166,158),7,7),46:('roller coaster',(200,90,80),1.6,1.6),47:('conveyor / goods line',(150,150,156),2.5,2.5)}
def area_class(k,t):
    g=t.get; l,n,le,am,ae,mm=g('landuse'),g('natural'),g('leisure'),g('amenity'),g('aeroway'),g('man_made')
    if g('location') in('underground','indoor') or g('indoor')=='yes': return 0
    if am=='parking' and g('parking') in('underground','multi-storey','rooftop'): return 0
    if ae: return dict(runway=14,taxiway=15,taxilane=15,apron=16,helipad=17,heliport=17,aerodrome=50).get(ae,0)
    if g('golf'): return dict(bunker=4,fairway=3,green=3,tee=3,rough=30,driving_range=3,water_hazard=24,lateral_water_hazard=24).get(g('golf'),0)
    if le:
        s=g('sport','') or ''
        c=dict(park=1,garden=57,nature_reserve=0,golf_course=2,swimming_pool=8,water_park=52,track=7,playground=48,stadium=49,sports_centre=49,common=30,recreation_ground=1,marina=0,horse_riding=30,dog_park=30,bathing_place=12,schoolyard=10,ice_rink=6,miniature_golf=3,outdoor_seating=10).get(le,0)
        if le=='garden' and (l in('residential',)): c=34
        if le=='pitch': c=5 if (s.split(';')[0] in('soccer','rugby','rugby_union','baseball','softball','cricket','american_football','hockey','field_hockey','golf','gateball','archery','multi','') and g('surface') not in('concrete','asphalt','tartan','acrylic','paved')) else 6
        if le=='track' and g('surface') in('grass','dirt','sand'): c=30
        if le=='track' and s.split(';')[0].strip() in('horse_racing','equestrian') and g('surface') not in('asphalt','concrete','paved','paving_stones','tartan','acrylic','rubber'): c=12 if g('surface') in('sand','dirt','earth') else 3   # racecourse: mown turf, not a running track
        if le=='swimming_pool' and g('covered')=='yes': c=0
        if c: return c
    if mm:
        c=dict(pier=11,breakwater=43,groyne=43,quay=11,jetty=11,storage_tank=47,silo=47,gasometer=47,bridge=44,wastewater_plant=45,water_works=45,works=35,reservoir_covered=30,embankment=30,dyke=30).get(mm,0)
        if c: return c
    if am in('parking',): return 9
    if am in('fountain',): return 56
    if g('waterway')=='boatyard' or (mm=='pumping_station' and n!='water' and g('water')): return 61
    if n=='water' or g('water') or g('waterway') in('riverbank','dock','boatyard','dam') or l in('reservoir','basin'):
        w=g('water',''); 
        if g('waterway')=='dam': return 42
        if w in('river','stream','oxbow') or g('waterway')=='riverbank': return 23
        if w in('canal','ditch','drain','lock','harbour','basin') or g('waterway')=='dock': return 25
        if w in('wastewater',): return 46
        if w=='fishpond' or l=='aquaculture': return 22
        if w=='pool' : return 24
        return 24
    if l:
        c=dict(residential=34,industrial=35,commercial=36,retail=36,farmland=31,aquaculture=22,grass=30,meadow=30,forest=28,construction=39,brownfield=39,greenfield=30,landfill=39,cemetery=19,recreation_ground=1,village_green=30,quarry=18,railway=41,military=40,orchard=32,plant_nursery=32,vineyard=32,greenhouse_horticulture=33,farmyard=54,flowerbed=57,highway=55,religious=53,education=37,institutional=37,port=20,harbour=20,garages=9,depot=41,salt_pond=22,allotments=31,logistics=35,winter_sports=30,animal_keeping=54,observatory=45,traffic_island=58).get(l,0)
        if l=='industrial' and (g('industrial') in('port','container_terminal','shipyard','terminal') or any(s in (g('name') or '')+(g('name:en') or '') for s in('码头','碼頭','港区','集装箱','貨櫃','Terminal','Port'))): c=20
        if c: return c
    if am: 
        c=dict(school=37,university=37,college=37,kindergarten=37,hospital=38,clinic=38,grave_yard=19,place_of_worship=53,bus_station=55,fuel=55,marketplace=59,parking_space=0,prison=40,motorcycle_parking=9,bicycle_parking=0,driver_training=55).get(am,0)
        if c: return c
    if n: 
        c=dict(wood=28,scrub=29,heath=29,grassland=30,bare_rock=13,scree=13,shingle=12,rock=13,sand=12,beach=12,wetland=26,mud=27,reef=13,shrubbery=57,flowerbed=57,tree_group=28,shoal=27).get(n,0)
        if n=='wetland' and g('wetland') in('tidalflat','saltern'): c=27
        if c: return c
    if g('plant:source')=='solar' or g('generator:source')=='solar': return 0 if g('location') in('roof','rooftop') else 21
    if g('power') in('substation','plant'): return 45
    if g('railway')=='platform' or g('public_transport')=='platform': return 51
    if g('area:highway'): return 58 if g('area:highway')=='traffic_island' else (10 if g('area:highway') in('footway','pedestrian','crossing') else 55)
    if g('highway') in('pedestrian','footway','platform','steps','corridor'): return 10
    if g('highway'): return 55
    if g('place')=='square': return 10
    if g('tourism') in('theme_park','zoo','attraction','picnic_site','camp_site','caravan_site'): return 52
    if g('place') in('village','hamlet'): return 54
    if g('landuse')=='grass': return 30
    return 0
def line_class(k,t):
    g=t.get; h,r,w,m,b=g('highway'),g('railway'),g('waterway'),g('man_made'),g('barrier')
    if g('area')=='yes' and h: return 0
    if h:
        if h in('proposed','planned','elevator','corridor','platform','services','rest_area','disused','crossing','yes','close','motorway_junction','bus_stop','traffic_island','junction','abandoned','razed'): return 0
        return dict(motorway=1,trunk=2,primary=3,secondary=4,tertiary=5,residential=6,unclassified=6,road=6,service=7,pedestrian=8,living_street=8,track=9,footway=10,path=11,bridleway=11,trailhead=11,steps=12,ladder=12,cycleway=13,motorway_link=14,trunk_link=15,primary_link=16,secondary_link=16,tertiary_link=16,busway=17,bus_guideway=17,construction=18,raceway=19,emergency_bay=7,escape=7).get(h,0)
    if r:
        if r=='rail': return 23 if g('service') in('yard','siding','spur','crossover') or g('usage') in('industrial','military') else (24 if g('highspeed')=='yes' or g('usage')=='highspeed' else 22)
        return dict(subway=25,light_rail=25,tram=25,monorail=25,narrow_gauge=23,disused=26,abandoned=26,funicular=27,miniature=27,preserved=27,construction=28).get(r,0)
    if g('aeroway'): return dict(runway=21,taxiway=20,taxilane=20).get(g('aeroway'),0)
    if w: return dict(river=30,canal=31,stream=32,tidal_channel=32,drain=33,ditch=33,dam=45,weir=45,lock_gate=45,pressurised=44,fairway=0).get(w,0)
    if g('route')=='ferry': return 34
    if g('power') in('line','minor_line'): return 35
    if g('aerialway') and g('aerialway') not in('station','pylon','proposed','zip_line'): return 36
    if m: return dict(pier=37,jetty=37,quay=0,breakwater=38,groyne=38,embankment=39,dyke=39,pipeline=44,goods_conveyor=47).get(m,0)
    if g('roller_coaster')=='track' or g('attraction') in('roller_coaster','water_slide'): return 46
    if b: return dict(retaining_wall=40,city_wall=40,wall=41,fence=41,hedge=41,guard_rail=0,handrail=0).get(b,0)
    if g('natural')=='cliff': return 42
    if g('natural')=='tree_row': return 43
    return 0
# single areas whose OSM tag does not show what stands there (OSM id -> class): reclaimed land tagged natural=sand is a building site, not a beach. Class and priority change after sorting, so order and row numbers stay.
AR_FIX={24254219:39,1601822976:39}   # Macau: New Urban Zone A; storage and building land beside the Taipa ferry terminal
# Platforms of underground stations do not belong on the ground: class 0 (the row stays in the table, nothing is drawn). i = OSM area id (way*2, relation*2+1), listed = ids of data/stations/underground_platforms.json.
PLAT_UP={2868260132,2868260134,   # Chencun side of the Guangzhou-Zhaoqing line: layer -4, but the only tracks beside them are on a viaduct
503231558,                        # Disneyland Resort: level -1, open tracks at grade under a canopy
508595562,508595552,                # Yau Tong 2 and 3: layer -1, but the surveyed storey lies at street level (7.2 m) and is not underground
884321170,884321178,              # Nam Cheong, West Rail / Tung Chung line: tracks at grade below the podium, concourse underneath
1566927360,2599834134}            # small covered platforms without a mode (41 and 10 m2): nothing says that they belong to the tunnel below
PLAT_DOWN={1926236160,1926236162,2615841560}   # metro platforms under construction whose own tracks run in tunnel; a tram and a siding at grade pass above
def platform_below(i,t,listed=()):
    if not(t.get('railway')=='platform' or t.get('public_transport')=='platform') or i in PLAT_UP: return False
    def n(k):
        try: return float(str(t.get(k,0)).split(';')[0])
        except ValueError: return 0.
    if n('layer')<0 or (n('level')<0 and n('layer')<=0) or t.get('location')=='underground' or i in PLAT_DOWN: return True
    return i in listed and not('BRT' in (t.get('name') or '') or t.get('bus')=='yes' or t.get('highway'))   # bus rapid transit stops stand on the road above the metro

"""documented rail depths (m below street) found in public sources; everything else follows the rules in anchors.py"""
DOC={('XRL','福田'):28.95,      # rail level at station centre, three levels underground (China News Service via huanqiu.com)
     ('GZ13','天河公园'):25.5}   # box about 27 m deep, three levels (ycwb.com, Aug 2025); rail = box depth less base slab
ELEV={}; STACK={}
# lowest rail level of tunnels under the estuary, m msl (deepest point published, position along the tunnel estimated)
DEEP={'HSJ':-112.,              # Pearl River mouth tunnel: 116 m under water at the deepest (ithome.com/CCTV, huanqiu.com)
      'XRL':-59.}               # Shiziyang tunnel: up to 62 m deep (news.ifeng.com)

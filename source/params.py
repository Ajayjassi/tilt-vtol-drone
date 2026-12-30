"""All sizes that drive the CAD. Change here, then run build.py again."""

from geo import Wing

MAIN_SPAN, REAR_SPAN = 1650, 1350
#            LE0  chord0 LE1  chord1 y1   z0  incidence  NACA(m, p, t)
MAIN = Wing(295, 268, 320, 220, 825, 0, 3.0, (0.03, 0.4, 0.12))
REAR = Wing(877, 210, 893, 186, 675, 10, 1.0, (0.02, 0.4, 0.11))

SKIN = 1.5  # wing skin, carbon/foam sandwich
FSKIN = 1.8  # fuselage skin

# Tilt units
TILT_MIN, TILT_HOVER, TILT_MAX = -5, 90, 105
FRONT_PIVOT = (150, 310)
REAR_PIVOT = (727, 210)
PROP_R = 127.0

# Servo, KM1203MD class. MEASURE the real one: these are not published by the maker.
SV_L, SV_W, SV_H = 23.0, 12.0, 26.0
SV_TAB_L, SV_TAB_T, SV_TAB_Z = 32.4, 2.2, 18.0
SV_SHAFT = 5.9  # shaft centre from the near end of the case

BOOM = 20.0  # square carbon tube, outside
BOOM_W = 1.25
GROUND = -172.0

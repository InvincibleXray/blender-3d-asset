"""00T sizes in mm. Axle frame: x along the car, y up, o outwards from the wheel centre. q = length along the arc at radius rm."""
NAME = ('BIANCO', 'ROSSO')
CAL = dict(
    Front=dict(angle=22., rm=178., L=116., r=(123., 227.), o=(-57., 50.), rotor=(190., -27., 11.), pad=(139., 187., 57.), pistons=(-42., 0., 42.), rp=163., bore=17., boss=-65., ends=92., bolts=(147., 205.), band=66., text=112.),
    Rear=dict(angle=158., rm=168., L=87., r=(123., 213.), o=(-54., 47.), rotor=(178., -24., 8.), pad=(131., 175., 46.), pistons=(-23., 23.), rp=153., bore=17., boss=-62., ends=68., bolts=(145., 193.), band=48., text=84.))
VOXEL = 1.25
ROTOR = dict(Front=dict(R=190., r=128., o=(-27., 11.), plate=11.5, rows=(137., 149., 161., 173., 183.)), Rear=dict(R=178., r=122., o=(-24., 8.), plate=9.5, rows=(131., 142., 153., 164., 172.)))
VANES, BOBBINS = 40, 10
# bearing housings: joints as in step00s/susp.py, seen from the wheel centre. low/up = heights of the two ball joints, link = steering or toe arm
UPRIGHT = dict(Front=dict(o=-54., low=-126., up=131., x=1, link=(110., -64.5, -87.)), Rear=dict(o=-54., low=-107., up=116., x=-1, link=(-110., -60., -75.)))

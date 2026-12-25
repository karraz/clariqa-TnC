CUTS=[(6.15,.3),(12.0,.3),(19.0,.3),(28.2,.5),(30.45,.5),(37.55,.3),(42.1,.2),(43.55,.6)]
LEAD=.4
def T(t):  # original voice time -> film time
    return LEAD+t+sum(g for c,g in CUTS if t>c)
END=56.5
FPS=12
def cutT(c):
    g=dict(CUTS)[c]; return T(c)+g/2
SHOTS=[('crowd',0,T(3.25)),('alone',T(3.25),cutT(6.15)),('arrive',cutT(6.15),T(10.05)),('call1',T(10.05),cutT(12.0)),
('train',cutT(12.0),T(16.25)),('trainclose',T(16.25),cutT(19.0)),('rain',cutT(19.0),T(23.55)),('warung',T(23.55),cutT(28.2)),
('name',cutT(28.2),cutT(30.45)),('nextday',cutT(30.45),T(34.75)),('remember',T(34.75),cutT(37.55)),
('roof',cutT(37.55),cutT(42.1)),('mak',cutT(42.1),cutT(43.55)),('final',cutT(43.55),END)]

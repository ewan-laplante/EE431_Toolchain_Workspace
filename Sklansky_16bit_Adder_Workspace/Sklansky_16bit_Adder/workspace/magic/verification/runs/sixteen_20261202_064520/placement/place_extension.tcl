load Sklansky_16bit_Combined
box values 4200um 945um 4201um 946um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G8
box values 4200um 840um 4201um 841um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G9
box values 4200um 1575um 4201um 1576um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G10
box values 4200um 1470um 4201um 1471um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G11
box values 4200um 1365um 4201um 1366um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G12
box values 4200um 1260um 4201um 1261um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G13
box values 4200um 1155um 4201um 1156um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G14
box values 4200um 1050um 4201um 1051um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G15
box values 4200um 105um 4201um 106um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P8
box values 4200um 0um 4201um 1um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P9
box values 4200um 735um 4201um 736um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P10
box values 4200um 630um 4201um 631um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P11
box values 4200um 525um 4201um 526um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P12
box values 4200um 420um 4201um 421um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P13
box values 4200um 315um 4201um 316um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P14
box values 4200um 210um 4201um 211um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P15
box values 4375um 105um 4376um 106um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P9_G8
box values 4375um 840um 4376um 841um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P11_G10
box values 4375um 945um 4376um 946um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P11_10
box values 4375um 210um 4376um 211um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P9_8
box values 4375um 630um 4376um 631um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P13_G12
box values 4375um 420um 4376um 421um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P15_G14
box values 4375um 525um 4376um 526um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P15_14
box values 4375um 735um 4376um 736um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P13_12
box values 4375um 315um 4376um 316um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P8_G7_0
box values 4375um 0um 4376um 1um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_S8
box values 4550um 210um 4551um 211um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P11_8
box values 4550um 105um 4551um 106um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P15_12
box values 4550um 0um 4551um 1um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P9_G7_0
box values 4550um 315um 4551um 316um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P10_8
box values 4550um 420um 4551um 421um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G9_8
box values 4550um 840um 4551um 841um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G11_10
box values 4550um 735um 4551um 736um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G13_12
box values 4550um 630um 4551um 631um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G15_14
box values 4550um 525um 4551um 526um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G8_0
box values 4725um 735um 4726um 736um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P10_G9_8
box values 4725um 630um 4726um 631um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P11_10_G9_8
box values 4725um 210um 4726um 211um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P15_14_G13_12
box values 4725um 315um 4726um 316um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P14_G13_12
box values 4725um 105um 4726um 106um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P15_8
box values 4725um 840um 4726um 841um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P10_8_G7_0
box values 4725um 525um 4726um 526um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P11_8_G7_0
box values 4725um 420um 4726um 421um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P12_8
box values 4725um 945um 4726um 946um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G9_0
box values 4725um 0um 4726um 1um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_S9
box values 4900um 315um 4901um 316um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P12_8_G7_0
box values 4900um 210um 4901um 211um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P13_8
box values 4900um 105um 4901um 106um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P15_8_G7_0
box values 4900um 735um 4901um 736um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G10_8
box values 4900um 630um 4901um 631um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G11_8
box values 4900um 420um 4901um 421um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G15_12
box values 4900um 525um 4901um 526um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G14_12
box values 4900um 0um 4901um 1um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_S10
box values 5075um 315um 5076um 316um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P12_G11_8
box values 5075um 0um 5076um 1um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P15_12_G11_8
box values 5075um 210um 5076um 211um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P13_8_G7_0
box values 5075um 105um 5076um 106um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P14_8
box values 5075um 525um 5076um 526um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G10_0
box values 5075um 420um 5076um 421um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G11_0
box values 5250um 210um 5251um 211um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P14_8_G7_0
box values 5250um 420um 5251um 421um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G12_8
box values 5250um 315um 5251um 316um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G15_8
box values 5250um 105um 5251um 106um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_S11
box values 5250um 0um 5251um 1um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_S12
box values 5425um 0um 5426um 1um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G12_8_P13_12
box values 5425um 105um 5426um 106um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G12_0
box values 5425um 210um 5426um 211um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_Cout
box values 5600um 105um 5601um 106um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G13_8
box values 5600um 0um 5601um 1um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_S13
box values 5775um 0um 5776um 1um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_P14_G13_8
box values 5775um 105um 5776um 106um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G13_0
box values 5950um 105um 5951um 106um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G14_8
box values 5950um 0um 5951um 1um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_S14
box values 6125um 0um 6126um 1um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_G14_0
box values 6300um 0um 6301um 1um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "Could not instantiate custom gate" }
identify U16_S15
save Sklansky_16bit_Combined
select top cell
expand
drc style drc(full)
box values -500um -200um 8000um 2700um
drc check
drc catchup
puts "SIXTEEN_PLACEMENT_DRC=[drc list count total]"
quit -noprompt

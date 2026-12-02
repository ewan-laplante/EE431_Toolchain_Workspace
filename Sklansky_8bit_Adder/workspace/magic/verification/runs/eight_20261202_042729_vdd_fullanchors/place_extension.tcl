# 8-bit placement: reuse every drawn shape and 22 gate placements of verified 4-bit
load Sklansky_8bit_Combined
box values 1400um 735um 1401um 736um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_G4
box values 1400um 630um 1401um 631um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_G5
box values 1400um 525um 1401um 526um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_G6
box values 1400um 420um 1401um 421um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_G7
box values 1575um 735um 1576um 736um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_n_AND_04
box values 2975um 735um 2976um 736um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_n_AND_05
box values 1575um 630um 1576um 631um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_n_AND_06
box values 1575um 420um 1576um 421um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_P7_6
box values 1925um 735um 1926um 736um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_n_AND_08
box values 1750um 525um 1751um 526um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_P7_4
box values 1575um 525um 1576um 526um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_P5_4
box values 2275um 735um 2276um 736um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_n_AND_11
box values 2625um 735um 2626um 736um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_n_AND_12
box values 1925um 630um 1926um 631um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_n_AND_13
box values 2275um 630um 2276um 631um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_n_AND_14
box values 1925um 525um 1926um 526um
set inst [getcell AND child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_P7_0
box values 1750um 735um 1751um 736um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_G5_4
box values 3150um 735um 3151um 736um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_G6_0
box values 1750um 630um 1751um 631um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_G7_6
box values 2100um 630um 2101um 631um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_G7_4
box values 2450um 735um 2451um 736um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_G4_0
box values 2800um 735um 2801um 736um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_G5_0
box values 2100um 735um 2101um 736um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_G6_4
box values 2450um 630um 2451um 631um
set inst [getcell OR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_G7_0
box values 1400um 315um 1401um 316um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_P4
box values 1400um 210um 1401um 211um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_P5
box values 1400um 105um 1401um 106um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_P6
box values 1400um 0um 1401um 1um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_P7
box values 2625um 630um 2626um 631um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_S5
box values 2975um 630um 2976um 631um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_S6
box values 3325um 735um 3326um 736um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_S7
box values 2275um 525um 2276um 526um
set inst [getcell XOR child ll parent ll]
if {$inst eq ""} { error "getcell failed" }
identify U_S4
save Sklansky_8bit_Combined
select top cell
expand
drc style drc(full)
box values -500um -200um 4200um 1300um
drc check
drc catchup
puts "EIGHT_PLACEMENT_DRC: [drc list count total]"
quit -noprompt

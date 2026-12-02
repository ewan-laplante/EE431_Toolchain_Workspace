# Single net proof-of-concept, NOT full-adder routed or LVS verified.
# Original source cells and placement are never overwritten.
load Sklansky_4bit_Placed
select top cell
puts "PHYSICAL_ROUTE_START: G0"
# G0/Y: AND locali -> G0
box values 29.620um 605.820um 29.980um 606.180um
paint viali
box values 29.600um 605.800um 30.000um 606.200um
paint metal1
box values 29.620um 605.820um 29.980um 606.180um
paint via1
box values 29.580um 605.780um 30.020um 606.220um
paint metal2
box values 29.700um 605.900um 95.100um 606.100um
paint metal2
box values 94.730um 605.730um 95.270um 606.270um
paint metal2
box values 94.800um 605.800um 95.200um 606.200um
paint via2
box values 94.730um 605.730um 95.270um 606.270um
paint metal3
# P1_and_G0/B: AND poly -> G0
box values 152.030um 507.530um 152.370um 507.870um
paint polycont
box values 152.020um 507.520um 152.380um 507.880um
paint viali
box values 152.000um 507.500um 152.400um 507.900um
paint metal1
box values 152.020um 507.520um 152.380um 507.880um
paint via1
box values 151.980um 507.480um 152.420um 507.920um
paint metal2
box values 94.900um 507.600um 152.300um 507.800um
paint metal2
box values 94.730um 507.430um 95.270um 507.970um
paint metal2
box values 94.800um 507.500um 95.200um 507.900um
paint via2
box values 94.730um 507.430um 95.270um 507.970um
paint metal3
# S1/B: XOR poly -> G0
box values 157.130um 719.130um 157.470um 719.470um
paint polycont
box values 157.120um 719.120um 157.480um 719.480um
paint viali
box values 157.100um 719.100um 157.500um 719.500um
paint metal1
box values 157.120um 719.120um 157.480um 719.480um
paint via1
box values 157.080um 719.080um 157.520um 719.520um
paint metal2
box values 94.900um 719.200um 157.400um 719.400um
paint metal2
box values 94.730um 719.030um 95.270um 719.570um
paint metal2
box values 94.800um 719.100um 95.200um 719.500um
paint via2
box values 94.730um 719.030um 95.270um 719.570um
paint metal3
box values 94.850um 507.550um 95.150um 719.450um
paint metal3
save Sklansky_4bit_Placed_G0_Trial
select top cell
expand
drc style drc(full)
drc catchup
puts "PHYSICAL_ROUTE_DRC_ERRORS: [drc list count total]"
puts "PHYSICAL_ROUTE_END: G0"
quit -noprompt

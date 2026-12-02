# Input/output port B0, trial x=-97.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START B0"
# Gate terminal G0/B (on poly)
box values 1.920um 607.420um 2.480um 607.980um
paint poly
box values 1.900um 607.400um 2.500um 608.000um
paint locali
box values 2.030um 607.530um 2.370um 607.870um
paint polycont
box values 2.020um 607.520um 2.380um 607.880um
paint viali
box values 1.900um 607.400um 2.500um 608.000um
paint metal1
box values 2.020um 607.520um 2.380um 607.880um
paint via1
box values 1.920um 607.420um 2.480um 607.980um
paint metal2
box values -97.100um 607.600um 2.300um 607.800um
paint metal2
box values -97.270um 607.430um -96.730um 607.970um
paint metal2
box values -97.200um 607.500um -96.800um 607.900um
paint via2
box values -97.270um 607.430um -96.730um 607.970um
paint metal3
# Gate terminal S0/B (on poly)
box values 7.020um 719.020um 7.580um 719.580um
paint poly
box values 7.000um 719.000um 7.600um 719.600um
paint locali
box values 7.130um 719.130um 7.470um 719.470um
paint polycont
box values 7.120um 719.120um 7.480um 719.480um
paint viali
box values 7.000um 719.000um 7.600um 719.600um
paint metal1
box values 7.120um 719.120um 7.480um 719.480um
paint via1
box values 7.020um 719.020um 7.580um 719.580um
paint metal2
box values -97.100um 719.200um 7.400um 719.400um
paint metal2
box values -97.270um 719.030um -96.730um 719.570um
paint metal2
box values -97.200um 719.100um -96.800um 719.500um
paint via2
box values -97.270um 719.030um -96.730um 719.570um
paint metal3
box values -97.150um 607.550um -96.850um 719.450um
paint metal3
box values -97.650um 662.850um -96.350um 664.150um
paint metal3
box values -97.100um 663.400um -96.900um 663.600um
label B0 center metal3
port B0 make 2 w
port B0 class input
port B0 use signal
save Sklansky_4bit_IO_Candidate
puts "IO_SAVED B0"
quit -noprompt

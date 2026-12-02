# Input/output port B1, trial x=-111.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START B1"
# Gate terminal G1/B (on poly)
box values 1.920um 407.420um 2.480um 407.980um
paint poly
box values 1.900um 407.400um 2.500um 408.000um
paint locali
box values 2.030um 407.530um 2.370um 407.870um
paint polycont
box values 2.020um 407.520um 2.380um 407.880um
paint viali
box values 1.900um 407.400um 2.500um 408.000um
paint metal1
box values 2.020um 407.520um 2.380um 407.880um
paint via1
box values 1.920um 407.420um 2.480um 407.980um
paint metal2
box values -111.100um 407.600um 2.300um 407.800um
paint metal2
box values -111.270um 407.430um -110.730um 407.970um
paint metal2
box values -111.200um 407.500um -110.800um 407.900um
paint via2
box values -111.270um 407.430um -110.730um 407.970um
paint metal3
# Gate terminal P1/B (on poly)
box values 7.020um 519.020um 7.580um 519.580um
paint poly
box values 7.000um 519.000um 7.600um 519.600um
paint locali
box values 7.130um 519.130um 7.470um 519.470um
paint polycont
box values 7.120um 519.120um 7.480um 519.480um
paint viali
box values 7.000um 519.000um 7.600um 519.600um
paint metal1
box values 7.120um 519.120um 7.480um 519.480um
paint via1
box values 7.020um 519.020um 7.580um 519.580um
paint metal2
box values -111.100um 519.200um 7.400um 519.400um
paint metal2
box values -111.270um 519.030um -110.730um 519.570um
paint metal2
box values -111.200um 519.100um -110.800um 519.500um
paint via2
box values -111.270um 519.030um -110.730um 519.570um
paint metal3
box values -111.150um 407.550um -110.850um 519.450um
paint metal3
box values -111.650um 462.850um -110.350um 464.150um
paint metal3
box values -111.100um 463.400um -110.900um 463.600um
label B1 center metal3
port B1 make 4 w
port B1 class input
port B1 use signal
save Sklansky_4bit_IO_Candidate
puts "IO_SAVED B1"
quit -noprompt

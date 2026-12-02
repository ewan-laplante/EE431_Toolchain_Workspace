# Input/output port B3, trial x=-139.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START B3"
# Gate terminal G3/B (on poly)
box values 1.920um 7.420um 2.480um 7.980um
paint poly
box values 1.900um 7.400um 2.500um 8.000um
paint locali
box values 2.030um 7.530um 2.370um 7.870um
paint polycont
box values 2.020um 7.520um 2.380um 7.880um
paint viali
box values 1.900um 7.400um 2.500um 8.000um
paint metal1
box values 2.020um 7.520um 2.380um 7.880um
paint via1
box values 1.920um 7.420um 2.480um 7.980um
paint metal2
box values -139.100um 7.600um 2.300um 7.800um
paint metal2
box values -139.270um 7.430um -138.730um 7.970um
paint metal2
box values -139.200um 7.500um -138.800um 7.900um
paint via2
box values -139.270um 7.430um -138.730um 7.970um
paint metal3
# Gate terminal P3/B (on poly)
box values 7.020um 119.020um 7.580um 119.580um
paint poly
box values 7.000um 119.000um 7.600um 119.600um
paint locali
box values 7.130um 119.130um 7.470um 119.470um
paint polycont
box values 7.120um 119.120um 7.480um 119.480um
paint viali
box values 7.000um 119.000um 7.600um 119.600um
paint metal1
box values 7.120um 119.120um 7.480um 119.480um
paint via1
box values 7.020um 119.020um 7.580um 119.580um
paint metal2
box values -139.100um 119.200um 7.400um 119.400um
paint metal2
box values -139.270um 119.030um -138.730um 119.570um
paint metal2
box values -139.200um 119.100um -138.800um 119.500um
paint via2
box values -139.270um 119.030um -138.730um 119.570um
paint metal3
box values -139.150um 7.550um -138.850um 119.450um
paint metal3
box values -139.650um 62.850um -138.350um 64.150um
paint metal3
box values -139.100um 63.400um -138.900um 63.600um
label B3 center metal3
port B3 make 8 w
port B3 class input
port B3 use signal
save Sklansky_4bit_IO_Candidate
puts "IO_SAVED B3"
quit -noprompt

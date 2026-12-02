# Input/output port B2, trial x=-125.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START B2"
# Gate terminal G2/B (on poly)
box values 1.920um 207.420um 2.480um 207.980um
paint poly
box values 1.900um 207.400um 2.500um 208.000um
paint locali
box values 2.030um 207.530um 2.370um 207.870um
paint polycont
box values 2.020um 207.520um 2.380um 207.880um
paint viali
box values 1.900um 207.400um 2.500um 208.000um
paint metal1
box values 2.020um 207.520um 2.380um 207.880um
paint via1
box values 1.920um 207.420um 2.480um 207.980um
paint metal2
box values -125.100um 207.600um 2.300um 207.800um
paint metal2
box values -125.270um 207.430um -124.730um 207.970um
paint metal2
box values -125.200um 207.500um -124.800um 207.900um
paint via2
box values -125.270um 207.430um -124.730um 207.970um
paint metal3
# Gate terminal P2/B (on poly)
box values 7.020um 319.020um 7.580um 319.580um
paint poly
box values 7.000um 319.000um 7.600um 319.600um
paint locali
box values 7.130um 319.130um 7.470um 319.470um
paint polycont
box values 7.120um 319.120um 7.480um 319.480um
paint viali
box values 7.000um 319.000um 7.600um 319.600um
paint metal1
box values 7.120um 319.120um 7.480um 319.480um
paint via1
box values 7.020um 319.020um 7.580um 319.580um
paint metal2
box values -125.100um 319.200um 7.400um 319.400um
paint metal2
box values -125.270um 319.030um -124.730um 319.570um
paint metal2
box values -125.200um 319.100um -124.800um 319.500um
paint via2
box values -125.270um 319.030um -124.730um 319.570um
paint metal3
box values -125.150um 207.550um -124.850um 319.450um
paint metal3
box values -125.650um 262.850um -124.350um 264.150um
paint metal3
box values -125.100um 263.400um -124.900um 263.600um
label B2 center metal3
port B2 make 6 w
port B2 class input
port B2 use signal
save Sklansky_4bit_IO_Candidate
puts "IO_SAVED B2"
quit -noprompt

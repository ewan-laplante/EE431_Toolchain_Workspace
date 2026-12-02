# Input/output port A2, trial x=-118.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START A2"
# Gate terminal G2/A (on poly)
box values 12.330um 209.530um 12.670um 209.870um
paint polycont
box values 12.320um 209.520um 12.680um 209.880um
paint viali
box values 12.300um 209.500um 12.700um 209.900um
paint metal1
box values 12.320um 209.520um 12.680um 209.880um
paint via1
box values 12.280um 209.480um 12.720um 209.920um
paint metal2
box values -118.100um 209.600um 12.600um 209.800um
paint metal2
box values -118.270um 209.430um -117.730um 209.970um
paint metal2
box values -118.200um 209.500um -117.800um 209.900um
paint via2
box values -118.270um 209.430um -117.730um 209.970um
paint metal3
# Gate terminal P2/A (on locali)
box values 14.020um 316.320um 14.380um 316.680um
paint viali
box values 14.000um 316.300um 14.400um 316.700um
paint metal1
box values 14.020um 316.320um 14.380um 316.680um
paint via1
box values 13.980um 316.280um 14.420um 316.720um
paint metal2
box values -118.100um 316.400um 14.300um 316.600um
paint metal2
box values -118.270um 316.230um -117.730um 316.770um
paint metal2
box values -118.200um 316.300um -117.800um 316.700um
paint via2
box values -118.270um 316.230um -117.730um 316.770um
paint metal3
box values -118.150um 209.550um -117.850um 316.650um
paint metal3
box values -118.650um 262.450um -117.350um 263.750um
paint metal3
box values -118.100um 263.000um -117.900um 263.200um
label A2 center metal3
port A2 make 5 w
port A2 class input
port A2 use signal
save Sklansky_4bit_IO_Candidate
puts "IO_SAVED A2"
quit -noprompt

# Input/output port S2, trial x=570.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START S2"
# Gate terminal S2/Y (on locali)
box values 514.100um 718.000um 514.700um 718.600um
paint locali
box values 514.220um 718.120um 514.580um 718.480um
paint viali
box values 514.100um 718.000um 514.700um 718.600um
paint metal1
box values 514.220um 718.120um 514.580um 718.480um
paint via1
box values 514.120um 718.020um 514.680um 718.580um
paint metal2
box values 514.300um 718.200um 570.100um 718.400um
paint metal2
box values 569.730um 718.030um 570.270um 718.570um
paint metal2
box values 569.800um 718.100um 570.200um 718.500um
paint via2
box values 569.730um 718.030um 570.270um 718.570um
paint metal3
box values 569.850um 718.150um 570.150um 839.150um
paint metal3
box values 569.350um 838.350um 570.650um 839.650um
paint metal3
box values 569.900um 838.900um 570.100um 839.100um
label S2 center metal3
port S2 make 11 n
port S2 class output
port S2 use signal
save Sklansky_4bit_IO_Candidate
puts "IO_SAVED S2"
quit -noprompt

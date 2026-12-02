# Input/output port S1, trial x=270.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START S1"
# Gate terminal S1/Y (on locali)
box values 214.100um 718.000um 214.700um 718.600um
paint locali
box values 214.220um 718.120um 214.580um 718.480um
paint viali
box values 214.100um 718.000um 214.700um 718.600um
paint metal1
box values 214.220um 718.120um 214.580um 718.480um
paint via1
box values 214.120um 718.020um 214.680um 718.580um
paint metal2
box values 214.300um 718.200um 270.100um 718.400um
paint metal2
box values 269.730um 718.030um 270.270um 718.570um
paint metal2
box values 269.800um 718.100um 270.200um 718.500um
paint via2
box values 269.730um 718.030um 270.270um 718.570um
paint metal3
box values 269.850um 718.150um 270.150um 827.150um
paint metal3
box values 269.350um 826.350um 270.650um 827.650um
paint metal3
box values 269.900um 826.900um 270.100um 827.100um
label S1 center metal3
port S1 make 10 n
port S1 class output
port S1 use signal
save Sklansky_4bit_IO_Candidate
puts "IO_SAVED S1"
quit -noprompt

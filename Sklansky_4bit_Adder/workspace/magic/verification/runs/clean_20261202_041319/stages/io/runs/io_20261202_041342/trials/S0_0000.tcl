# Input/output port S0, trial x=120.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START S0"
# Gate terminal S0/Y (on locali)
box values 64.100um 718.000um 64.700um 718.600um
paint locali
box values 64.220um 718.120um 64.580um 718.480um
paint viali
box values 64.100um 718.000um 64.700um 718.600um
paint metal1
box values 64.220um 718.120um 64.580um 718.480um
paint via1
box values 64.120um 718.020um 64.680um 718.580um
paint metal2
box values 64.300um 718.200um 120.100um 718.400um
paint metal2
box values 119.730um 718.030um 120.270um 718.570um
paint metal2
box values 119.800um 718.100um 120.200um 718.500um
paint via2
box values 119.730um 718.030um 120.270um 718.570um
paint metal3
box values 119.850um 718.150um 120.150um 815.150um
paint metal3
box values 119.350um 814.350um 120.650um 815.650um
paint metal3
box values 119.900um 814.900um 120.100um 815.100um
label S0 center metal3
port S0 make 9 n
port S0 class output
port S0 use signal
save Sklansky_4bit_IO_Candidate
puts "IO_SAVED S0"
quit -noprompt

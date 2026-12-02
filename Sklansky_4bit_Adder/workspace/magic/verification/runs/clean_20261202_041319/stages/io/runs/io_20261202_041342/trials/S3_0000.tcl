# Input/output port S3, trial x=870.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START S3"
# Gate terminal S3/Y (on locali)
box values 814.100um 718.000um 814.700um 718.600um
paint locali
box values 814.220um 718.120um 814.580um 718.480um
paint viali
box values 814.100um 718.000um 814.700um 718.600um
paint metal1
box values 814.220um 718.120um 814.580um 718.480um
paint via1
box values 814.120um 718.020um 814.680um 718.580um
paint metal2
box values 814.300um 718.200um 870.100um 718.400um
paint metal2
box values 869.730um 718.030um 870.270um 718.570um
paint metal2
box values 869.800um 718.100um 870.200um 718.500um
paint via2
box values 869.730um 718.030um 870.270um 718.570um
paint metal3
box values 869.850um 718.150um 870.150um 851.150um
paint metal3
box values 869.350um 850.350um 870.650um 851.650um
paint metal3
box values 869.900um 850.900um 870.100um 851.100um
label S3 center metal3
port S3 make 12 n
port S3 class output
port S3 use signal
save Sklansky_4bit_IO_Candidate
puts "IO_SAVED S3"
quit -noprompt

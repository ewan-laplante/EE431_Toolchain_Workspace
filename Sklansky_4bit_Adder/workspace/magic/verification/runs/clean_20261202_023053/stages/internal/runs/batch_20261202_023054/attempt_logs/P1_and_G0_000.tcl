# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: P1_and_G0; x=245.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: P1_and_G0"
# terminal P1_and_G0/Y on locali
box values 179.620um 505.820um 179.980um 506.180um
paint viali
box values 179.600um 505.800um 180.000um 506.200um
paint metal1
box values 179.620um 505.820um 179.980um 506.180um
paint via1
box values 179.580um 505.780um 180.020um 506.220um
paint metal2
box values 179.700um 505.900um 245.100um 506.100um
paint metal2
box values 244.730um 505.730um 245.270um 506.270um
paint metal2
box values 244.800um 505.800um 245.200um 506.200um
paint via2
box values 244.730um 505.730um 245.270um 506.270um
paint metal3
# terminal G1_0/B on poly
box values 314.970um 711.150um 315.310um 711.490um
paint polycont
box values 314.960um 711.140um 315.320um 711.500um
paint viali
box values 314.940um 711.120um 315.340um 711.520um
paint metal1
box values 314.960um 711.140um 315.320um 711.500um
paint via1
box values 314.920um 711.100um 315.360um 711.540um
paint metal2
box values 244.900um 711.220um 315.240um 711.420um
paint metal2
box values 244.730um 711.050um 245.270um 711.590um
paint metal2
box values 244.800um 711.120um 245.200um 711.520um
paint via2
box values 244.730um 711.050um 245.270um 711.590um
paint metal3
box values 244.850um 505.850um 245.150um 711.470um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: P1_and_G0"
quit -noprompt

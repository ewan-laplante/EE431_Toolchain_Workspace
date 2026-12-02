# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: P2_and_G1_0; x=545.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: P2_and_G1_0"
# terminal P2_and_G1_0/Y on locali
box values 479.620um 605.820um 479.980um 606.180um
paint viali
box values 479.600um 605.800um 480.000um 606.200um
paint metal1
box values 479.620um 605.820um 479.980um 606.180um
paint via1
box values 479.580um 605.780um 480.020um 606.220um
paint metal2
box values 479.700um 605.900um 545.100um 606.100um
paint metal2
box values 544.730um 605.730um 545.270um 606.270um
paint metal2
box values 544.800um 605.800um 545.200um 606.200um
paint via2
box values 544.730um 605.730um 545.270um 606.270um
paint metal3
# terminal G2_0/B on poly
box values 614.970um 711.150um 615.310um 711.490um
paint polycont
box values 614.960um 711.140um 615.320um 711.500um
paint viali
box values 614.940um 711.120um 615.340um 711.520um
paint metal1
box values 614.960um 711.140um 615.320um 711.500um
paint via1
box values 614.920um 711.100um 615.360um 711.540um
paint metal2
box values 544.900um 711.220um 615.240um 711.420um
paint metal2
box values 544.730um 711.050um 545.270um 711.590um
paint metal2
box values 544.800um 711.120um 545.200um 711.520um
paint via2
box values 544.730um 711.050um 545.270um 711.590um
paint metal3
box values 544.850um 605.850um 545.150um 711.470um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: P2_and_G1_0"
quit -noprompt

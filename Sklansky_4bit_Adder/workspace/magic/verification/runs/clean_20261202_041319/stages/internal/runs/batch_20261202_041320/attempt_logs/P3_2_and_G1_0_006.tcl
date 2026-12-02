# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: P3_2_and_G1_0; x=545.00um; branch shift=-10.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: P3_2_and_G1_0"
# terminal P3_2_and_G1_0/Y on locali
box values 479.500um 505.700um 480.100um 506.300um
paint locali
box values 479.620um 505.820um 479.980um 506.180um
paint viali
box values 479.500um 505.700um 480.100um 506.300um
paint metal1
box values 479.620um 505.820um 479.980um 506.180um
paint via1
box values 479.520um 505.720um 480.080um 506.280um
paint metal2
box values 479.700um 495.900um 479.900um 506.100um
paint metal2
box values 479.700um 495.900um 545.100um 496.100um
paint metal2
box values 544.730um 495.730um 545.270um 496.270um
paint metal2
box values 544.800um 495.800um 545.200um 496.200um
paint via2
box values 544.730um 495.730um 545.270um 496.270um
paint metal3
# terminal G3_0/B on poly
box values 614.860um 611.040um 615.420um 611.600um
paint poly
box values 614.840um 611.020um 615.440um 611.620um
paint locali
box values 614.970um 611.150um 615.310um 611.490um
paint polycont
box values 614.960um 611.140um 615.320um 611.500um
paint viali
box values 614.840um 611.020um 615.440um 611.620um
paint metal1
box values 614.960um 611.140um 615.320um 611.500um
paint via1
box values 614.860um 611.040um 615.420um 611.600um
paint metal2
box values 615.040um 601.220um 615.240um 611.420um
paint metal2
box values 544.900um 601.220um 615.240um 601.420um
paint metal2
box values 544.730um 601.050um 545.270um 601.590um
paint metal2
box values 544.800um 601.120um 545.200um 601.520um
paint via2
box values 544.730um 601.050um 545.270um 601.590um
paint metal3
box values 544.850um 495.850um 545.150um 601.470um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: P3_2_and_G1_0"
quit -noprompt

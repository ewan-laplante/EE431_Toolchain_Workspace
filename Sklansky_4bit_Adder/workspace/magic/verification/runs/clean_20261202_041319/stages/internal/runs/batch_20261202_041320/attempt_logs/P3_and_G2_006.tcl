# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: P3_and_G2; x=245.00um; branch shift=-10.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: P3_and_G2"
# terminal P3_and_G2/Y on locali
box values 179.500um 305.700um 180.100um 306.300um
paint locali
box values 179.620um 305.820um 179.980um 306.180um
paint viali
box values 179.500um 305.700um 180.100um 306.300um
paint metal1
box values 179.620um 305.820um 179.980um 306.180um
paint via1
box values 179.520um 305.720um 180.080um 306.280um
paint metal2
box values 179.700um 295.900um 179.900um 306.100um
paint metal2
box values 179.700um 295.900um 245.100um 296.100um
paint metal2
box values 244.730um 295.730um 245.270um 296.270um
paint metal2
box values 244.800um 295.800um 245.200um 296.200um
paint via2
box values 244.730um 295.730um 245.270um 296.270um
paint metal3
# terminal G3_2/B on poly
box values 314.860um 511.040um 315.420um 511.600um
paint poly
box values 314.840um 511.020um 315.440um 511.620um
paint locali
box values 314.970um 511.150um 315.310um 511.490um
paint polycont
box values 314.960um 511.140um 315.320um 511.500um
paint viali
box values 314.840um 511.020um 315.440um 511.620um
paint metal1
box values 314.960um 511.140um 315.320um 511.500um
paint via1
box values 314.860um 511.040um 315.420um 511.600um
paint metal2
box values 315.040um 501.220um 315.240um 511.420um
paint metal2
box values 244.900um 501.220um 315.240um 501.420um
paint metal2
box values 244.730um 501.050um 245.270um 501.590um
paint metal2
box values 244.800um 501.120um 245.200um 501.520um
paint via2
box values 244.730um 501.050um 245.270um 501.590um
paint metal3
box values 244.850um 295.850um 245.150um 501.470um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: P3_and_G2"
quit -noprompt

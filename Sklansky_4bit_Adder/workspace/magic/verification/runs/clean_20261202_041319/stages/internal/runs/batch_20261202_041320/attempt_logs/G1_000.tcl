# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: G1; x=170.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: G1"
# terminal G1/Y on locali
box values 29.500um 405.700um 30.100um 406.300um
paint locali
box values 29.620um 405.820um 29.980um 406.180um
paint viali
box values 29.500um 405.700um 30.100um 406.300um
paint metal1
box values 29.620um 405.820um 29.980um 406.180um
paint via1
box values 29.520um 405.720um 30.080um 406.280um
paint metal2
box values 29.700um 405.900um 170.100um 406.100um
paint metal2
box values 169.730um 405.730um 170.270um 406.270um
paint metal2
box values 169.800um 405.800um 170.200um 406.200um
paint via2
box values 169.730um 405.730um 170.270um 406.270um
paint metal3
# terminal G1_0/A on poly
box values 305.640um 712.130um 306.200um 712.690um
paint poly
box values 305.620um 712.110um 306.220um 712.710um
paint locali
box values 305.750um 712.240um 306.090um 712.580um
paint polycont
box values 305.740um 712.230um 306.100um 712.590um
paint viali
box values 305.620um 712.110um 306.220um 712.710um
paint metal1
box values 305.740um 712.230um 306.100um 712.590um
paint via1
box values 305.640um 712.130um 306.200um 712.690um
paint metal2
box values 169.900um 712.310um 306.020um 712.510um
paint metal2
box values 169.730um 712.140um 170.270um 712.680um
paint metal2
box values 169.800um 712.210um 170.200um 712.610um
paint via2
box values 169.730um 712.140um 170.270um 712.680um
paint metal3
box values 169.850um 405.850um 170.150um 712.560um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: G1"
quit -noprompt

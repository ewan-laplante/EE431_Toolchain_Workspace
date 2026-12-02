# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: G3; x=175.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: G3"
# terminal G3/Y on locali
box values 29.620um 5.820um 29.980um 6.180um
paint viali
box values 29.600um 5.800um 30.000um 6.200um
paint metal1
box values 29.620um 5.820um 29.980um 6.180um
paint via1
box values 29.580um 5.780um 30.020um 6.220um
paint metal2
box values 29.700um 5.900um 175.100um 6.100um
paint metal2
box values 174.730um 5.730um 175.270um 6.270um
paint metal2
box values 174.800um 5.800um 175.200um 6.200um
paint via2
box values 174.730um 5.730um 175.270um 6.270um
paint metal3
# terminal G3_2/A on poly
box values 305.750um 512.240um 306.090um 512.580um
paint polycont
box values 305.740um 512.230um 306.100um 512.590um
paint viali
box values 305.720um 512.210um 306.120um 512.610um
paint metal1
box values 305.740um 512.230um 306.100um 512.590um
paint via1
box values 305.700um 512.190um 306.140um 512.630um
paint metal2
box values 174.900um 512.310um 306.020um 512.510um
paint metal2
box values 174.730um 512.140um 175.270um 512.680um
paint metal2
box values 174.800um 512.210um 175.200um 512.610um
paint via2
box values 174.730um 512.140um 175.270um 512.680um
paint metal3
box values 174.850um 5.850um 175.150um 512.560um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: G3"
quit -noprompt

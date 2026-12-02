# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: G3_2; x=470.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: G3_2"
# terminal G3_2/Y on locali
box values 337.490um 520.240um 338.090um 520.840um
paint locali
box values 337.610um 520.360um 337.970um 520.720um
paint viali
box values 337.490um 520.240um 338.090um 520.840um
paint metal1
box values 337.610um 520.360um 337.970um 520.720um
paint via1
box values 337.510um 520.260um 338.070um 520.820um
paint metal2
box values 337.690um 520.440um 470.100um 520.640um
paint metal2
box values 469.730um 520.270um 470.270um 520.810um
paint metal2
box values 469.800um 520.340um 470.200um 520.740um
paint via2
box values 469.730um 520.270um 470.270um 520.810um
paint metal3
# terminal G3_0/A on poly
box values 605.640um 612.130um 606.200um 612.690um
paint poly
box values 605.620um 612.110um 606.220um 612.710um
paint locali
box values 605.750um 612.240um 606.090um 612.580um
paint polycont
box values 605.740um 612.230um 606.100um 612.590um
paint viali
box values 605.620um 612.110um 606.220um 612.710um
paint metal1
box values 605.740um 612.230um 606.100um 612.590um
paint via1
box values 605.640um 612.130um 606.200um 612.690um
paint metal2
box values 469.900um 612.310um 606.020um 612.510um
paint metal2
box values 469.730um 612.140um 470.270um 612.680um
paint metal2
box values 469.800um 612.210um 470.200um 612.610um
paint via2
box values 469.730um 612.140um 470.270um 612.680um
paint metal3
box values 469.850um 520.390um 470.150um 612.560um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: G3_2"
quit -noprompt

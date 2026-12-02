# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: G3_2; x=470.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: G3_2"
# terminal G3_2/Y on locali
box values 337.610um 520.360um 337.970um 520.720um
paint viali
box values 337.590um 520.340um 337.990um 520.740um
paint metal1
box values 337.610um 520.360um 337.970um 520.720um
paint via1
box values 337.570um 520.320um 338.010um 520.760um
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
box values 605.750um 612.240um 606.090um 612.580um
paint polycont
box values 605.740um 612.230um 606.100um 612.590um
paint viali
box values 605.720um 612.210um 606.120um 612.610um
paint metal1
box values 605.740um 612.230um 606.100um 612.590um
paint via1
box values 605.700um 612.190um 606.140um 612.630um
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

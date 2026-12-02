# Experimental power tap: S3/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN S3/VDD"
box values 774.720um 738.720um 775.280um 739.280um
paint metal1
box values 774.820um 738.820um 775.180um 739.180um
paint via1
box values 774.700um 738.700um 775.300um 739.300um
paint metal2
box values 774.800um 738.800um 775.200um 739.200um
paint via2
box values 774.660um 738.660um 775.340um 739.340um
paint metal3
box values 774.760um 738.760um 775.240um 739.240um
paint via3
box values 774.560um 738.560um 775.440um 739.440um
paint metal4
box values 774.620um 738.620um 980.380um 739.380um
paint metal4
box values 979.600um 738.600um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED S3/VDD"
quit -noprompt

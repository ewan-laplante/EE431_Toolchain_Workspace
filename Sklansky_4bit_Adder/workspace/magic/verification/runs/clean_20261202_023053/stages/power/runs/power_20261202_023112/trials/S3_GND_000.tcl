# Experimental power tap: S3/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN S3/GND"
box values 775.220um 701.220um 775.780um 701.780um
paint metal1
box values 775.320um 701.320um 775.680um 701.680um
paint via1
box values 775.200um 701.200um 775.800um 701.800um
paint metal2
box values 775.300um 701.300um 775.700um 701.700um
paint via2
box values 775.160um 701.160um 775.840um 701.840um
paint metal3
box values 775.260um 701.260um 775.740um 701.740um
paint via3
box values 775.060um 701.060um 775.940um 701.940um
paint metal4
box values -250.380um 701.120um 775.880um 701.880um
paint metal4
box values -250.400um 701.100um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED S3/GND"
quit -noprompt

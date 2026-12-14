#!/usr/bin/env python3
import os

# Target input and output files as requested
THEFILE = 'rc3_functional_curated_ENAcompliant_26_12_10.gff'
REDUCED_FILE = 'rc3_functional_curated_ENAcompliant_26_12_10_reduced.gff'

def clean_gff():
    if not os.path.exists(THEFILE):
        print(f"Error: The file '{THEFILE}' does not exist.")
        return

    print(f"Reading {THEFILE}...")

    with open(THEFILE, 'r') as infile, open(REDUCED_FILE, 'w') as red_out:
        for line in infile:
            # Instantly write header/comment lines to the output file
            if line.startswith('#'):
                red_out.write(line)
                continue
            
            columns = line.rstrip('\r\n').split('\t')
            
            # GFF data rows must have at least 9 columns
            if len(columns) >= 9:
                col9 = columns[8]
                
                # Split the individual attributes by semicolon
                attributes = col9.split(';')
                
                # Filter out any attribute starting with 'Dbxref='
                filtered_attributes = [
                    attr for attr in attributes 
                    if not attr.strip().startswith('Dbxref=')
                ]
                
                # Re-join the remaining attributes back together
                columns[8] = ';'.join(filtered_attributes)
                
                # Write the updated row to reduced.gff
                red_out.write('\t'.join(columns) + '\n')
            else:
                # If a line lacks 9 columns but isn't a comment, preserve it as-is
                red_out.write(line)

    print(f"Processing complete! Reduced data saved to: {REDUCED_FILE}")

if __name__ == '__main__':
    clean_gff()

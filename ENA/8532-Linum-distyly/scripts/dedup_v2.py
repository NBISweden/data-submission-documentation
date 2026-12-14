#!/usr/bin/env python3
import sys
from collections import defaultdict

# INPUT AND OUTPUT FILES
INPUT_GFF = "rc3_functional_curated_ENAcompliant_26_12_10_reduced.gff" # Change to your actual raw GFF name
OUTPUT_GFF = "rc3_functional_curated_ENAcompliant_26_12_10_reduced_dedup.gff"

def clean_gff():
    print("Step 1: Mapping exon structures to parent mRNAs...")
    # Dictionary to hold exons grouped by their Parent ID: {parent_id: [(start, end), ...]}
    mrna_exons = defaultdict(list)
    
    # First pass: Parse exons to determine the exact structure of each mRNA
    with open(INPUT_GFF, 'r') as f:
        for line in f:
            if line.startswith('#') or not line.strip():
                continue
            parts = line.rstrip().split('\t')
            if len(parts) < 9:
                continue
                
            feature_type = parts[2]
            attributes = parts[8]
            
            if feature_type == 'exon':
                # Extract Parent ID
                attrs = dict(item.split('=', 1) for item in attributes.split(';') if '=' in item)
                parent = attrs.get('Parent')
                if parent:
                    # GFF coordinates are 1-based integers
                    mrna_exons[parent].append((int(parts[3]), int(parts[4])))

    print("Step 2: Identifying structurally identical duplicate mRNAs...")
    # Sort exons for each mRNA to ensure reliable structural comparison
    mrna_footprints = {}
    for mrna_id, exons in mrna_exons.items():
        sorted_exons = tuple(sorted(exons))
        mrna_footprints[mrna_id] = sorted_exons

    # Track unique structures per chromosome/strand to find duplicates
    # Key: (seqid, strand, exon_tuple) -> Value: first_mrna_id
    unique_structures = {}
    mRNAs_to_delete = set()
    
    # Read GFF again to capture mRNA genomic properties
    with open(INPUT_GFF, 'r') as f:
        for line in f:
            if line.startswith('#') or not line.strip():
                continue
            parts = line.rstrip().split('\t')
            if len(parts) < 9:
                continue
                
            feature_type = parts[2]
            if feature_type == 'mRNA':
                seqid = parts[0]
                strand = parts[6]
                attrs = dict(item.split('=', 1) for item in parts[8].split(';') if '=' in item)
                mrna_id = attrs.get('ID')
                
                if not mrna_id:
                    continue
                
                # Fetch the exon structure for this mRNA
                structure = mrna_footprints.get(mrna_id, ())
                # Create a unique structural signature for this locus
                signature = (seqid, strand, structure)
                
                if signature in unique_structures:
                    # This structure has been seen before! Mark this ID for deletion.
                    mRNAs_to_delete.add(mrna_id)
                else:
                    unique_structures[signature] = mrna_id

    print(f"--> Found {len(mRNAs_to_delete)} duplicate mRNA transcripts to remove.")

    print("Step 3: Writing out the deduplicated GFF file...")
    # Third pass: Write out all lines, omitting duplicate mRNAs and their children
    with open(INPUT_GFF, 'r') as infile, open(OUTPUT_GFF, 'w') as outfile:
        for line in infile:
            if line.startswith('#'):
                outfile.write(line)
                continue
                
            parts = line.rstrip().split('\t')
            if len(parts) < 9:
                outfile.write(line)
                continue
                
            feature_type = parts[2]
            attrs = dict(item.split('=', 1) for item in parts[8].split(';') if '=' in item)
            
            # If the feature is a duplicate mRNA, skip it
            if feature_type == 'mRNA':
                mrna_id = attrs.get('ID')
                if mrna_id in mRNAs_to_delete:
                    continue
            
            # If the feature is a child (exon/CDS) of a duplicate mRNA, skip it
            if feature_type in ['exon', 'CDS', 'three_prime_UTR', 'five_prime_UTR']:
                parent_id = attrs.get('Parent')
                if parent_id in mRNAs_to_delete:
                    continue
                    
            outfile.write(line)

    print(f"Success! Cleaned GFF saved as: {OUTPUT_GFF}")

if __name__ == '__main__':
    clean_gff()

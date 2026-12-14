#!/usr/bin/env python3
import os
import sys
from collections import defaultdict

# --- CONFIGURATION ---
# Replace these filenames with your actual file paths
GFF_FILE = "rc3_functional_curated_ENAcompliant_26_12_10_reduced_dedup.gff"
FASTA_FILE = "L_leonii_v1_nuclear.fasta"
OUTPUT_FILE = "Linum_leonii_final_cleaned.gff"
# ---------------------

def load_fasta(fasta_path):
    print("--> Loading FASTA genome into memory...")
    genome = {}
    current_id = None
    seq_parts = []
    
    with open(fasta_path, 'r') as f:
        for line in f:
            line = line.strip()
            if line.startswith('>'):
                if current_id:
                    genome[current_id] = "".join(seq_parts)
                current_id = line.split()[0][1:]  # Strip '>' and trailing descriptions
                seq_parts = []
            else:
                seq_parts.append(line)
        if current_id:
            genome[current_id] = "".join(seq_parts)
    return genome

def parse_attributes(attr_string):
    """Safely converts GFF3 attribute column into a dictionary."""
    attrs = {}
    for item in attr_string.split(';'):
        if '=' in item:
            k, v = item.strip().split('=', 1)
            attrs[k] = v
    return attrs

def process_annotation():
    if not os.path.exists(GFF_FILE) or not os.path.exists(FASTA_FILE):
        print(f"Error: Ensure both {GFF_FILE} and {FASTA_FILE} exist.")
        return

    # 1. Load genome sequences
    genome = load_fasta(FASTA_FILE)

    # Data structures for tracking
    gene_coords = {}          # (chrom, start, end, strand) -> primary_gene_id
    gene_redirects = {}       # duplicate_gene_id -> primary_gene_id
    
    mrna_to_gene = {}         # mrna_id -> parent_gene_id
    gene_to_mrnas = defaultdict(set) # gene_id -> set(mrna_ids)
    
    mrna_cds_regions = defaultdict(list) # mrna_id -> [(chrom, start, end)]

    print("--> Pass 1: Analyzing gene duplication and mapping mRNA/CDS boundaries...")
    with open(GFF_FILE, 'r') as f:
        for line in f:
            if line.startswith('#') or not line.strip():
                continue
            parts = line.rstrip().split('\t')
            if len(parts) < 9:
                continue
                
            chrom, _, feature, start, end, _, strand, _, attrs_str = parts
            start, end = int(start), int(end)
            attrs = parse_attributes(attrs_str)
            
            if feature == 'gene':
                gene_id = attrs.get('ID')
                loc_key = (chrom, start, end, strand)
                if loc_key in gene_coords:
                    # Duplicate found! Redirect this gene to the primary one
                    gene_redirects[gene_id] = gene_coords[loc_key]
                else:
                    gene_coords[loc_key] = gene_id
                    
            elif feature == 'mRNA':
                mrna_id = attrs.get('ID')
                parent_gene = attrs.get('Parent')
                if mrna_id and parent_gene:
                    mrna_to_gene[mrna_id] = parent_gene
                    
            elif feature == 'CDS':
                parent_mrna = attrs.get('Parent')
                if parent_mrna:
                    mrna_cds_regions[parent_mrna].append((chrom, start, end))

    # Apply gene redirects to our mRNA mappings
    for mrna_id, gene_id in mrna_to_gene.items():
        actual_gene_id = gene_redirects.get(gene_id, gene_id)
        gene_to_mrnas[actual_gene_id].add(mrna_id)
        mrna_to_gene[mrna_id] = actual_gene_id

    print("--> Pass 2: Screening translations for high-X content (>50% Ns)...")
    bad_mrnas = set()
    for mrna_id, regions in mrna_cds_regions.items():
        total_len = 0
        n_count = 0
        for chrom, start, end in regions:
            if chrom in genome:
                # GFF is 1-based inclusive; Python slicing is 0-based exclusive
                subseq = genome[chrom][start-1:end].upper()
                total_len += len(subseq)
                n_count += subseq.count('N')
        
        if total_len > 0 and (n_count / total_len) > 0.50:
            bad_mrnas.add(mrna_id)

    print(f"    * Flagged {len(bad_mrnas)} mRNAs due to high ambiguous bases (>50% X).")

    print("--> Pass 3: Generating clean, deduplicated GFF file...")
    written_genes = set()
    skipped_duplicates_count = 0
    
    with open(GFF_FILE, 'r') as infile, open(OUTPUT_FILE, 'w') as outfile:
        for line in infile:
            if line.startswith('#'):
                outfile.write(line)
                continue
            parts = line.rstrip().split('\t')
            if len(parts) < 9:
                outfile.write(line)
                continue
                
            chrom, source, feature, start, end, score, strand, phase, attrs_str = parts
            attrs = parse_attributes(attrs_str)
            
            if feature == 'gene':
                gene_id = attrs.get('ID')
                # If this is a duplicate gene row, skip writing it entirely
                if gene_id in gene_redirects:
                    skipped_duplicates_count += 1
                    continue
                
                # Check if this gene has any surviving valid mRNAs left
                surviving_mrnas = gene_to_mrnas[gene_id] - bad_mrnas
                if not surviving_mrnas:
                    # If all its transcripts were bad/deleted, drop the empty gene row
                    continue
                
                outfile.write(line)
                written_genes.add(gene_id)
                
            elif feature == 'mRNA':
                mrna_id = attrs.get('ID')
                if mrna_id in bad_mrnas:
                    continue
                
                # Merge Qualifiers: Update parent to the primary gene ID if it was a duplicate
                orig_parent = attrs.get('Parent')
                actual_parent = gene_redirects.get(orig_parent, orig_parent)
                
                if actual_parent not in written_genes:
                    continue # Parent gene was dropped completely
                
                # Reconstruct attribute string with updated Parent
                attrs['Parent'] = actual_parent
                new_attr_str = ";".join([f"{k}={v}" for k, v in attrs.items()])
                parts[8] = new_attr_str
                outfile.write('\t'.join(parts) + '\n')
                
            elif feature in ['exon', 'CDS', 'three_prime_UTR', 'five_prime_UTR']:
                parent_mrna = attrs.get('Parent')
                if parent_mrna in bad_mrnas:
                    continue
                
                # If its ultimate grandparent gene was dropped, drop this feature too
                grandparent_gene = mrna_to_gene.get(parent_mrna)
                if grandparent_gene not in written_genes:
                    continue
                    
                outfile.write(line)
            else:
                # Keep chromosomes, scaffolds, and alternative non-RNA feature structural elements
                outfile.write(line)

    print("\nProcessing complete!")
    print(f" - Merged {skipped_duplicates_count} duplicated gene loci blocks together.")
    print(f" - Cleaned GFF saved to: {OUTPUT_FILE}")

if __name__ == '__main__':
    process_annotation()

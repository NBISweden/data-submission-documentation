# Update annotation of *L. leonii*
The annotation of *L. leonii* is missing in the public nuclear assembly, [GCA_982375205](https://www.ebi.ac.uk/ena/browser/view/GCA_982375205.1). The reason is that the wrong .gff file was submitted.

## Bioinformatician's checklist
* it is the manually curated version of the L. leonii annotation gff
* the TSS1 gene has been labelled
* the Dbxref section has been removed from column 9
* two genes were combined into one by the final python script. So, there is one gene less
* the modified .json files are shown below. These are generated with this command: EMBLmyGFF3 --expose_translations
and then manually updated
* I have run the EMBL flat file conversion using the code below. Validation of the flat file was successful
* I have added the python scripts to the github repository and updated the methods document for L. leonii

## Steps
### Make ENA compliant GFF from the manually curated mrna gff file.
```
module load conda/2019.10
conda activate /sw/anaconda/2019.10/envs/agat
/home/lucso605/DEV/agat_create_ENA_compliant_gff_vmaker.pl -gff rc3_functional_curated_wTSS1.gff -o rc3_functional_curated_ENAcompliant_26_12_10.gff
conda deactivate
module unload conda/2019.10
```

### Run python scripts to reduce size
```
python3 scripts/reduce_dbxref_v2.py
python3 scripts/dedup_v2.py
python3 scripts/fix_ena_errors_v2.py
```

### Convert to EMBL flat file. 
Note that two of the .json files generated with "EMBLmyGFF3 --expose_translations" were used for submission: [attributes](./scripts/translation_gff_attribute_to_embl_qualifier.json) and [features](./scripts/translation_gff_feature_to_embl_feature.json)

```
source /projects/martin/prog/bin/conda_init.sh
conda activate /home/asoares/.conda/envs/EMBLmyGFF3

EMBLmyGFF3 Linum_leonii_final_cleaned.gff L_leonii_v1_nuclear.fasta --topology linear --molecule_type 'genomic DNA' --transl_table 1 --species 'Linum leonii' --locus_tag LINLEO --project_id PRJEB108304 -o Linum_leonii_final_cleaned.embl
gzip -k Linum_leonii_final_cleaned.embl
```
### Rename so it matches the file name in the manifest
mv Linum_leonii_final_cleaned.embl.gz Linum_leonii_nuclear_assembly.embl.gz

### Validate
```
java -jar ~/webin-cli-10.0.0.jar -username Webin-XXX -password YYY -context genome -manifest Manifest_leonii_nuc.txt -validate
```

## Data stewards checklist
* Ensure manifest is correct, update assembly name to version 2, see [version 2](./data/Manifest_leonii_nuc_v2.txt)
* Manually inspect embl flat file, does it seem correct (initial lines, are they sorted in appearing order, etc)?
    * There are multiple mRNA and CDS within the same gene, but these seems to be okay to keep
    * Genes seems to be sorted within contig:
    ```
    awk '$3 == "gene" && $1 == "ptg000001l" {print $1, $4, $5, $9}' Linum_leonii_final_cleaned.gff3 | head -n 20
    ```

* Rerun validation with new manifest, then submit
    ```
    java -jar ~/webin-cli-10.0.0.jar -username Webin-XXX -password YYY -context genome -manifest Manifest_leonii_nuc_v2.txt -validate
    ```
* Receipt:
    ```
    INFO : Connecting to FTP server : webin2.ebi.ac.uk
    INFO : Creating report file: /home/yvonnek/Linum_yvonne/Leonii-nuclear/./webin-cli.report
    INFO : Uploading file: /home/yvonnek/Linum_yvonne/Leonii-nuclear/Linum_leonii_nuclear_assembly_v2.embl.gz
    INFO : Files have been successfully uploaded.
    INFO : The submission has been completed successfully. The following analysis accession was assigned to the submission: ERZ30693106
    ```
    
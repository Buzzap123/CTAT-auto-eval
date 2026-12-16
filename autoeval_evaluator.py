#takes in saved model responses -> extracts TSVs from responses -> compares column counts and labels with templates -> saves evaluation CSV
import pandas as pd
import os
import csv 
import io

# Folder containing the generator's full text responses
output_folder = 'results/generated_responses/'
template_folder = 'template_files/'

columns = [
    'Template File', 'Problem',
    'Delivered', 'Importable', 'Order of Path',
    'Language', 'Hint Accuracy', 'Success Messages',
    'Buggy Links', 'Column Count', 'Labels Matching',
    'Constant rows', 'Hint Structure', 'Answers Correct',
    'Concept', 'Complexity',
    'Scenario', 'Values',
    'Realism',
    'Question Still in Story',
    "Doesn't Over-Scaffold",
    'Comments'
]

def extract_tsv(text):
    start = text.find("```tsv\n")
    if start == -1:
        raise ValueError("No TSV block found")
    start += len("```tsv\n")
    end = text.find("```",start)

    if end == -1:
        raise ValueError("Closing TSV not found")
    return text[start:end]


all_response_files = [
    f for f in os.listdir(output_folder)
    if f.endswith('.txt')
]

all_evaluations = []

for file in all_response_files:
    file_path = os.path.join(output_folder, file)
    
    template_name = file.rsplit('_prompt', 1)[0] + '.tsv'

    try:
        with open(file_path, encoding='utf-8') as response_file:
            response_text = response_file.read()

        tsv_text = extract_tsv(response_text)
        generated_rows = list(csv.reader(
            io.StringIO(tsv_text),
            delimiter='\t'
        ))

        #Load the corresponding template file
        
        template_path = os.path.join(template_folder, template_name)

        with open(template_path, encoding='utf-8-sig', newline='') as template_file:
            template_rows = list(csv.reader(
                template_file,
                delimiter='\t'
            ))
        #Automated Structural Evaluation Logic

        #Delivered
        isResponse = tsv_text.strip()

        #Order of Path
        template_paths = []
        for row in template_rows:
            if len(row)>0 and row[0].startswith('Path '):
                template_paths.append(row)

        generated_paths = []
        for row in generated_rows:
            if len(row) > 0 and row[0].startswith('Path '):
                generated_paths.append(row)

        expected_paths = [
            [row[0]] + [row[1]] * 10
            for row in template_paths
        ]

        if generated_paths != expected_paths:
            path_result = 'Fail'
        elif not expected_paths:
            path_result = 'N/A'
        else:
            path_result = 'Pass'

        # Compare Labels Matching
        generated_labels = []
        template_labels = []

        for row in generated_rows:
            if len(row) > 0:
                generated_labels.append(row[0])
            else:
                generated_labels.append(None)

        for row in template_rows:
            if len(row) > 0:
                template_labels.append(row[0])
            else:
                template_labels.append(None)

        labels_matching = generated_labels == template_labels

        #Column count check
        column_count_correct = True 

        if len(generated_rows) == 0:
            column_count_correct = False 

        for row in generated_rows:
            if len(row) != 11:
                column_count_correct =False 
                break

        all_evaluations.append({
            'Delivered': 'Pass' if isResponse else 'Fail',
            'Template File': template_name,
            'Column Count': 'Pass' if column_count_correct else 'Fail',
            'Order of Path': path_result, 
            'Labels Matching': 'Pass' if labels_matching else 'Fail',
            'Comments': ''
        })

    except ValueError as e:
        all_evaluations.append({
            'Template File': template_name,
            'Delivered': 'Fail',
            'Comments': f"TSV extraction failed for {file}: {e}"
        })

# Creates a DataFrame with all metrics
all_evaluations_df = pd.DataFrame(all_evaluations).reindex(
    columns=columns,
    fill_value='Not evaluated'
)

# Saves evaluation table
all_evaluations_df.to_csv('results/evaluations.csv', index=False)

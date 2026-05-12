import openpyxl

PERIOD = "2026.1"
CLASS_SUFFIX = "5.003.01N"

# Collect all disciplines for this class from turmas_updated.xlsx
wb_ref = openpyxl.load_workbook("turmas_updated.xlsx")
ws_ref = wb_ref.active
disciplines = []  # list of (disc_code, full_code) in order
for row in ws_ref.iter_rows(min_row=2, values_only=True):
    disc_code, full_code = row[0], row[3]
    if disc_code is not None and full_code is not None:
        if str(full_code).endswith(CLASS_SUFFIX):
            disciplines.append((str(disc_code), str(full_code)))

# Read the student matrícula list from alunos_turma.xlsx
wb_src = openpyxl.load_workbook("alunos_turma.xlsx")
ws_src = wb_src.active
matriculas = []
for row in ws_src.iter_rows(min_row=2, values_only=True):
    matricula = row[3]
    if matricula is not None:
        matriculas.append(matricula)

# Build output: one block per discipline, same students repeated
out_rows = []
for disc_code, full_code in disciplines:
    for matricula in matriculas:
        out_rows.append((PERIOD, disc_code, full_code, matricula))

# Write output
wb_out = openpyxl.Workbook()
ws_out = wb_out.active
ws_out.append(["Período Letivo", "Disciplina (Código)", "Código da Turma",
               "Matrícula (IES) ou e-mail do aluno"])
for row in out_rows:
    ws_out.append(list(row))
wb_out.save("alunos_turma_updated.xlsx")
print(f"Done. {len(disciplines)} disciplines × {len(matriculas)} students = {len(out_rows)} rows")

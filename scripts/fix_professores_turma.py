import openpyxl

SRC = "6-NOVA_-_Planilha_Bonsae_Vinculo_Professores_as_Turmas_IES.xlsx - PREENCHIDO.xlsx"
OUT = "professores_turma_updated.xlsx"

# Build lookup: {(disciplina_int, class_suffix): full_code}
wb_ref = openpyxl.load_workbook("turmas_updated.xlsx")
ws_ref = wb_ref.active
lookup = {}
for row in ws_ref.iter_rows(min_row=2, values_only=True):
    disc_code, full_code = row[0], row[3]
    if disc_code is not None and full_code is not None:
        suffix = str(full_code).rsplit(" - ", 1)[-1]
        lookup[(int(disc_code), suffix)] = str(full_code)

# Read source
wb_src = openpyxl.load_workbook(SRC)
ws_src = wb_src.active

current_suffix = None
out_rows = []

for row in ws_src.iter_rows(min_row=2, values_only=True):
    disc, code, prof = row[0], row[1], row[2]
    if not any([disc, code, prof]):
        continue  # skip empty rows
    if code is not None:
        current_suffix = str(code)
    full_code = lookup.get((int(disc), current_suffix), current_suffix)
    out_rows.append((disc, full_code, prof))

# Write output
wb_out = openpyxl.Workbook()
ws_out = wb_out.active
ws_out.append(["Disciplina (código)", "Código da turma",
               "Professores(as) responsavel(eis) matricula ou e-mail"])
for row in out_rows:
    ws_out.append(list(row))
wb_out.save(OUT)
print(f"Done. {len(out_rows)} rows written to {OUT}")

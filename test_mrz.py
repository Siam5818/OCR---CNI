from app.mrz_parser import compute_check_digit, parse_td1

doc_number_field = "SN1234567"
doc_check = compute_check_digit(doc_number_field)
optional_l1 = "".ljust(15, "<")
line1 = f"IDSEN{doc_number_field}{doc_check}{optional_l1}"

birth_field = "990512"
birth_check = compute_check_digit(birth_field)
expiry_field = "300512"
expiry_check = compute_check_digit(expiry_field)
optional_l2 = "".ljust(11, "<")
composite_data = doc_number_field + str(doc_check) + optional_l1 + birth_field + str(birth_check) + expiry_field + str(expiry_check) + optional_l2
composite_check = compute_check_digit(composite_data)
line2 = f"{birth_field}{birth_check}F{expiry_field}{expiry_check}SEN{optional_l2}{composite_check}"

line3 = "NDIAYE<<FATOU".ljust(30, "<")

r = parse_td1(line1, line2, line3)
print(r)
print("Valide:", r.is_fully_valid)
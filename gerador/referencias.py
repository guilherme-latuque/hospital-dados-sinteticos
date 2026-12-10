"""Cadastros de apoio da base fictícia.

Tudo aqui é inventado ou vem de classificações públicas (CID-10).
Nenhum valor foi copiado de um sistema real.
"""

ESTABELECIMENTOS = [
    # id, nome, cidade_id
    (1, "Hospital Modelo - Unidade Central", 1),
    (2, "Hospital Modelo - Unidade Norte", 2),
]

# Cidades reais (dado público), de uma região escolhida ao acaso,
# só para permitir visuais de mapa no Power BI.
CIDADES = [
    # id, nome, uf, peso (participação na procedência dos pacientes)
    (1, "Curitiba", "PR", 0.40),
    (2, "São José dos Pinhais", "PR", 0.10),
    (3, "Colombo", "PR", 0.07),
    (4, "Araucária", "PR", 0.05),
    (5, "Pinhais", "PR", 0.05),
    (6, "Campo Largo", "PR", 0.04),
    (7, "Almirante Tamandaré", "PR", 0.04),
    (8, "Fazenda Rio Grande", "PR", 0.04),
    (9, "Piraquara", "PR", 0.03),
    (10, "Ponta Grossa", "PR", 0.03),
    (11, "Paranaguá", "PR", 0.03),
    (12, "Lapa", "PR", 0.02),
    (13, "Rio Negro", "PR", 0.02),
    (14, "Campo Magro", "PR", 0.02),
    (15, "Quatro Barras", "PR", 0.02),
    (16, "Joinville", "SC", 0.02),
    (17, "Mafra", "SC", 0.01),
    (18, "Londrina", "PR", 0.01),
]

CONVENIOS = [
    # id, nome, tipo, fator_preco, participacao
    (1, "SUS", "SUS", 0.45, 0.45),
    (2, "Saúde Alfa", "CONVENIO", 1.00, 0.16),
    (3, "Vida Beta Assistência", "CONVENIO", 0.95, 0.12),
    (4, "Gama Saúde Empresarial", "CONVENIO", 1.10, 0.09),
    (5, "Cooperativa Delta", "CONVENIO", 0.90, 0.08),
    (6, "Particular", "PARTICULAR", 1.40, 0.10),
]

PLANOS = [
    # id, convenio_id, nome
    (1, 1, "SUS"),
    (2, 2, "Alfa Essencial"), (3, 2, "Alfa Plus"), (4, 2, "Alfa Premium"),
    (5, 3, "Beta Básico"), (6, 3, "Beta Executivo"),
    (7, 4, "Gama Empresarial"), (8, 4, "Gama Master"),
    (9, 5, "Delta Regional"), (10, 5, "Delta Nacional"),
    (11, 6, "Particular"),
]

ESPECIALIDADES = [
    # id, nome, nº de prestadores (base)
    (1, "Clínica Médica", 30),
    (2, "Pediatria", 14),
    (3, "Cardiologia", 10),
    (4, "Ortopedia", 12),
    (5, "Cirurgia Geral", 12),
    (6, "Ginecologia e Obstetrícia", 12),
    (7, "Neurologia", 6),
    (8, "Pneumologia", 5),
    (9, "Oncologia", 6),
    (10, "Nefrologia", 4),
    (11, "Gastroenterologia", 5),
    (12, "Urologia", 5),
    (13, "Radiologia", 8),
    (14, "Patologia Clínica", 4),
    (15, "Medicina Intensiva", 10),
]

# CID-10: classificação pública da OMS.
CIDS = [
    ("I10", "Hipertensão essencial (primária)", "IX - Doenças do aparelho circulatório"),
    ("I21.9", "Infarto agudo do miocárdio não especificado", "IX - Doenças do aparelho circulatório"),
    ("I50.9", "Insuficiência cardíaca não especificada", "IX - Doenças do aparelho circulatório"),
    ("I48", "Flutter e fibrilação atrial", "IX - Doenças do aparelho circulatório"),
    ("I64", "Acidente vascular cerebral não especificado", "IX - Doenças do aparelho circulatório"),
    ("J18.9", "Pneumonia não especificada", "X - Doenças do aparelho respiratório"),
    ("J06.9", "Infecção aguda das vias aéreas superiores", "X - Doenças do aparelho respiratório"),
    ("J44.1", "DPOC com exacerbação aguda", "X - Doenças do aparelho respiratório"),
    ("J45.9", "Asma não especificada", "X - Doenças do aparelho respiratório"),
    ("J21.9", "Bronquiolite aguda não especificada", "X - Doenças do aparelho respiratório"),
    ("E11.9", "Diabetes mellitus tipo 2 sem complicações", "IV - Doenças endócrinas"),
    ("E66.9", "Obesidade não especificada", "IV - Doenças endócrinas"),
    ("N39.0", "Infecção do trato urinário", "XIV - Doenças do aparelho geniturinário"),
    ("N18.9", "Doença renal crônica não especificada", "XIV - Doenças do aparelho geniturinário"),
    ("N20.0", "Calculose do rim", "XIV - Doenças do aparelho geniturinário"),
    ("N40", "Hiperplasia da próstata", "XIV - Doenças do aparelho geniturinário"),
    ("K35.8", "Apendicite aguda", "XI - Doenças do aparelho digestivo"),
    ("K80.2", "Calculose da vesícula biliar", "XI - Doenças do aparelho digestivo"),
    ("K29.7", "Gastrite não especificada", "XI - Doenças do aparelho digestivo"),
    ("K40.9", "Hérnia inguinal", "XI - Doenças do aparelho digestivo"),
    ("A41.9", "Septicemia não especificada", "I - Doenças infecciosas"),
    ("A09", "Diarreia e gastroenterite infecciosa", "I - Doenças infecciosas"),
    ("S72.0", "Fratura do colo do fêmur", "XIX - Lesões e causas externas"),
    ("S52.5", "Fratura da extremidade distal do rádio", "XIX - Lesões e causas externas"),
    ("S06.0", "Concussão cerebral", "XIX - Lesões e causas externas"),
    ("S93.4", "Entorse do tornozelo", "XIX - Lesões e causas externas"),
    ("M54.5", "Dor lombar baixa", "XIII - Doenças osteomusculares"),
    ("M17.9", "Gonartrose não especificada", "XIII - Doenças osteomusculares"),
    ("O80", "Parto único espontâneo", "XV - Gravidez, parto e puerpério"),
    ("O82", "Parto único por cesariana", "XV - Gravidez, parto e puerpério"),
    ("Z34.9", "Supervisão de gravidez normal", "XXI - Fatores que influenciam o estado de saúde"),
    ("C50.9", "Neoplasia maligna da mama", "II - Neoplasias"),
    ("C34.9", "Neoplasia maligna dos brônquios ou pulmões", "II - Neoplasias"),
    ("C18.9", "Neoplasia maligna do cólon", "II - Neoplasias"),
    ("C61", "Neoplasia maligna da próstata", "II - Neoplasias"),
    ("G40.9", "Epilepsia não especificada", "VI - Doenças do sistema nervoso"),
    ("G43.9", "Enxaqueca não especificada", "VI - Doenças do sistema nervoso"),
    ("R10.4", "Dor abdominal", "XVIII - Sintomas e sinais"),
    ("R50.9", "Febre não especificada", "XVIII - Sintomas e sinais"),
    ("R07.4", "Dor torácica não especificada", "XVIII - Sintomas e sinais"),
    ("Z00.0", "Exame médico geral", "XXI - Fatores que influenciam o estado de saúde"),
    ("Z01.7", "Exame de laboratório", "XXI - Fatores que influenciam o estado de saúde"),
    ("P07.3", "Outros recém-nascidos pré-termo", "XVI - Afecções perinatais"),
]

# CIDs mais prováveis por especialidade (pesos relativos)
CID_POR_ESPECIALIDADE = {
    1: {"I10": 4, "E11.9": 4, "J18.9": 2, "N39.0": 2, "A09": 1, "R50.9": 1, "A41.9": 1, "E66.9": 1, "R10.4": 1},
    2: {"J06.9": 5, "J21.9": 3, "A09": 3, "J45.9": 2, "R50.9": 3, "P07.3": 1},
    3: {"I10": 4, "I21.9": 2, "I50.9": 2, "I48": 2, "R07.4": 2},
    4: {"S72.0": 2, "S52.5": 2, "S93.4": 3, "M54.5": 3, "M17.9": 2},
    5: {"K35.8": 2, "K80.2": 3, "K40.9": 3, "R10.4": 2},
    6: {"O80": 3, "O82": 3, "Z34.9": 4, "N39.0": 1},
    7: {"I64": 3, "G40.9": 2, "G43.9": 3, "S06.0": 1},
    8: {"J44.1": 3, "J45.9": 2, "J18.9": 3},
    9: {"C50.9": 3, "C34.9": 2, "C18.9": 2, "C61": 2},
    10: {"N18.9": 4, "N20.0": 2},
    11: {"K29.7": 4, "K80.2": 2, "R10.4": 2},
    12: {"N40": 3, "N20.0": 3, "C61": 1},
    13: {"Z01.7": 1, "Z00.0": 2},
    14: {"Z01.7": 3, "Z00.0": 1},
    15: {"A41.9": 3, "I21.9": 2, "I64": 2, "J18.9": 2, "I50.9": 1},
}

ORIGENS = [
    (1, "Agendamento"),
    (2, "Demanda espontânea"),
    (3, "Resgate / SAMU"),
    (4, "Encaminhamento de outro serviço"),
    (5, "Pronto-socorro do próprio hospital"),
    (6, "Internação eletiva"),
    (7, "Pedido médico externo"),
]

CARATERES = [(1, "Eletivo"), (2, "Urgência/Emergência")]

MOTIVOS_ALTA = [
    # id, nome, sn_obito
    (1, "Alta - atendimento concluído", False),
    (2, "Alta melhorada", False),
    (3, "Alta a pedido", False),
    (4, "Transferência para outro serviço", False),
    (5, "Encaminhado para internação", False),
    (6, "Evasão", False),
    (7, "Óbito", True),
]

TIPOS_ACOMODACAO = [
    # id, nome, sn_uti
    (1, "Enfermaria", False),
    (2, "Apartamento", False),
    (3, "Semi-intensiva", False),
    (4, "UTI Adulto", True),
    (5, "UTI Neonatal", True),
]

# Classes de leito usadas na alocação: (chave, tipo_acomodacao_id, nome da unidade, sexo)
CLASSES_LEITO = {
    "ENF_M": (1, "Clínica Médica e Cirúrgica - Masculina", "M"),
    "ENF_F": (1, "Clínica Médica e Cirúrgica - Feminina", "F"),
    "PED": (1, "Pediatria", "A"),
    "MAT": (1, "Maternidade", "F"),
    "APTO": (2, "Apartamentos", "A"),
    "SEMI": (3, "Unidade Semi-intensiva", "A"),
    "UTI": (4, "UTI Adulto", "A"),
    "UTIN": (5, "UTI Neonatal", "A"),
}

PROCEDIMENTOS = [
    # código, descrição, grupo, valor de referência (R$, fictício)
    ("CON001", "Consulta em consultório", "CONSULTA", 150.00),
    ("CON002", "Consulta em pronto-socorro", "CONSULTA", 180.00),
    ("CON003", "Visita hospitalar", "CONSULTA", 120.00),
    ("LAB001", "Hemograma completo", "EXAME", 18.00),
    ("LAB002", "Glicemia", "EXAME", 8.00),
    ("LAB003", "Creatinina", "EXAME", 9.00),
    ("LAB004", "Proteína C reativa", "EXAME", 22.00),
    ("LAB005", "Urina tipo 1", "EXAME", 12.00),
    ("LAB006", "Gasometria arterial", "EXAME", 45.00),
    ("LAB007", "Troponina", "EXAME", 60.00),
    ("LAB008", "Hemocultura", "EXAME", 55.00),
    ("IMG001", "Radiografia de tórax", "EXAME", 70.00),
    ("IMG002", "Ultrassonografia de abdome", "EXAME", 180.00),
    ("IMG003", "Tomografia computadorizada de crânio", "EXAME", 420.00),
    ("IMG004", "Tomografia computadorizada de tórax", "EXAME", 480.00),
    ("IMG005", "Ressonância magnética", "EXAME", 900.00),
    ("IMG006", "Eletrocardiograma", "EXAME", 40.00),
    ("IMG007", "Ecocardiograma", "EXAME", 320.00),
    ("DIA001", "Diária de enfermaria", "DIARIA", 450.00),
    ("DIA002", "Diária de apartamento", "DIARIA", 900.00),
    ("DIA003", "Diária de semi-intensiva", "DIARIA", 1600.00),
    ("DIA004", "Diária de UTI adulto", "DIARIA", 2800.00),
    ("DIA005", "Diária de UTI neonatal", "DIARIA", 3000.00),
    ("MAT001", "Kit de soroterapia", "MATMED", 35.00),
    ("MAT002", "Antibiótico injetável (dose)", "MATMED", 85.00),
    ("MAT003", "Analgésico injetável (dose)", "MATMED", 12.00),
    ("MAT004", "Material de curativo", "MATMED", 25.00),
    ("MAT005", "Kit de cateterismo venoso", "MATMED", 60.00),
    ("CIR001", "Apendicectomia", "CIRURGIA", 3500.00),
    ("CIR002", "Colecistectomia videolaparoscópica", "CIRURGIA", 6500.00),
    ("CIR003", "Herniorrafia inguinal", "CIRURGIA", 3200.00),
    ("CIR004", "Artroplastia de quadril", "CIRURGIA", 18000.00),
    ("CIR005", "Parto cesariana", "CIRURGIA", 4200.00),
    ("CIR006", "Parto normal", "CIRURGIA", 2600.00),
    ("CIR007", "Angioplastia coronariana", "CIRURGIA", 15000.00),
    ("TAX001", "Taxa de sala de observação", "TAXA", 95.00),
    ("TAX002", "Taxa de sala cirúrgica", "TAXA", 1200.00),
]

CIRURGIA_POR_CID = {
    "K35.8": "CIR001", "K80.2": "CIR002", "K40.9": "CIR003", "S72.0": "CIR004",
    "O82": "CIR005", "O80": "CIR006", "I21.9": "CIR007",
}

NOMES_F = """Ana Maria Juliana Mariana Fernanda Patrícia Aline Camila Bruna Amanda Letícia
Larissa Beatriz Gabriela Carolina Vanessa Débora Renata Tatiane Priscila Daniela Luana Sabrina
Jéssica Natália Isabela Rafaela Bianca Viviane Simone Cláudia Sandra Lúcia Helena Rosana Márcia
Vera Sônia Regina Terezinha Aparecida Laura Alice Sofia Valentina Heloísa Manuela Lívia Cecília
Lorena Eduarda Clara Yasmin Elaine Cristiane Adriana Luciana Silvana Rita""".split()

NOMES_M = """José João Antônio Francisco Carlos Paulo Pedro Lucas Luiz Marcos Luís Gabriel
Rafael Daniel Marcelo Bruno Eduardo Felipe Raimundo Rodrigo Manoel Mateus André Fernando Fábio
Leonardo Gustavo Guilherme Leandro Tiago Anderson Ricardo Márcio Jorge Sebastião Alexandre Roberto
Edson Diego Vitor Sérgio Cláudio Matheus Thiago Geraldo Adriano Luciano Júlio Renato Alex Vinícius
Rogério Samuel Ronaldo Mário Flávio Arthur Heitor Davi Bernardo Miguel Enzo Henrique""".split()

SOBRENOMES = """Silva Santos Oliveira Souza Rodrigues Ferreira Alves Pereira Lima Gomes Costa
Ribeiro Martins Carvalho Almeida Lopes Soares Fernandes Vieira Barbosa Rocha Dias Nascimento
Andrade Moreira Nunes Marques Machado Mendes Freitas Cardoso Ramos Gonçalves Santana Teixeira
Moura Correia Cavalcanti Araújo Monteiro Pinto Campos Castro Batista Duarte Reis Farias Rezende
Moraes Brito Siqueira Tavares Borges Fonseca Medeiros Queiroz Coelho Prado Vasconcelos Pacheco
Bastos Toledo Bueno Xavier Fagundes Amaral Assis Barros Leite Peixoto Antunes Cunha""".split()

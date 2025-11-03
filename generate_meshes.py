"""
Script para gerar malhas automaticamente no GMSH variando parâmetros
Autor: Script automatizado
Data: 2025
"""

import numpy as np
import os
import subprocess
import shutil
from pathlib import Path

# Configurações
GMSH_PATH = r"C:\Users\ymarc\OneDrive\Desktop\ITA_2025\AED_26\Lab 3\gmsh-4.14.0-Windows64\gmsh.exe"  # Ajuste conforme sua instalação
GEO_TEMPLATE = "placa_mod.geo"
GEO_TEMP = "placa_temp.geo"

# Diretórios de saída
BASE_DIR = r"C:\Users\ymarc\OneDrive\Desktop\ITA_2025\AED_26\Lab9_Atividade1710_Refactored"
DIR_HORIZONTAL = os.path.join(BASE_DIR, "Analise_Horizontal")
DIR_VERTICAL = os.path.join(BASE_DIR, "Analise_Vertical")

def find_gmsh():
    """Tenta encontrar o executável do GMSH em locais comuns"""
    possible_paths = [
        r"C:\Users\ymarc\OneDrive\Desktop\ITA_2025\AED_26\Lab 3\gmsh-4.14.0-Windows64\gmsh.exe",
        r"C:\Program Files\gmsh-4.11.1-Windows64\gmsh.exe",
        r"C:\Program Files\gmsh-4.12.0-Windows64\gmsh.exe",
        r"C:\Program Files\gmsh-4.13.0-Windows64\gmsh.exe",
        r"C:\Program Files\gmsh-4.14.0-Windows64\gmsh.exe",
        r"C:\Program Files (x86)\gmsh-4.11.1-Windows64\gmsh.exe",
        r"C:\gmsh\gmsh.exe",
    ]
    
    # Verifica se gmsh está no PATH
    try:
        result = subprocess.run(['gmsh', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            return 'gmsh'
    except:
        pass
    
    # Verifica caminhos comuns
    for path in possible_paths:
        if os.path.exists(path):
            return path
    
    return None

def create_geo_file(x_inlet, H_dom, output_geo):
    """Cria arquivo .geo com parâmetros especificados"""

    # Cálculo de x_inlet corrigido (progressão horizontal)
    rh=1.12
    lh0=0.06*(rh-1)/((rh**25)-1)
    print(f"lh0 = {lh0}")
    n_h = np.floor(np.log(-(x_inlet/lh0)*(rh-1) + 1)/np.log(rh))
    print(f"n_h = {n_h}")
    
    # Cálculo de H_dom corrigido (progressão vertical)
    rv=1.2
    lv0=0.03*(rv-1)/((rv**65)-1)  # Comprimento inicial vertical (baseado no comprimento da placa)
    print(f"lv0 = {lv0}")
    n_v = np.floor(np.log((H_dom/lv0)*(rv-1) + 1)/np.log(rv))
    print(f"n_v = {n_v}")

    x_inlet_final = -lh0*(rh**n_h - 1)/(rh-1)
    H_dom_final = lv0*((rv**n_v)-1)/(rv-1)

    print(f"x_inlet = {x_inlet}")
    print(f"x_inlet_final = {x_inlet_final}")
    print(f"H_dom = {H_dom}")
    print(f"H_dom_final = {H_dom_final}")
    
    # Template do arquivo .geo
    geo_content = f"""
h=1.0;
rh=1.12;
rv=1.2;
x_inlet={x_inlet_final};
H_dom = {H_dom_final};

Point(1)={{x_inlet,0,0,h}};
Point(2)={{0,0,0,h}};
Point(3)={{0.3048,0,0,h}};
Point(4)={{0.3048,H_dom,0,h}};
Point(5)={{0,H_dom,0,h}};
Point(6)={{x_inlet,H_dom,0,h}};

Line(1)={{1,2}};
Line(2)={{2,3}};
Line(3)={{3,4}};
Line(4)={{4,5}};
Line(5)={{5,6}};
Line(6)={{6,1}};

Transfinite Curve {{1}} = {int(n_h)} Using Progression 1/rh; 
Transfinite Curve {{2}} = 41 Using Progression rh;
Transfinite Curve {{3}} = {int(n_v)} Using Progression rv;
Transfinite Curve {{3}} = {int(n_v)} Using Progression rv;
Transfinite Curve {{4}} = 41 Using Progression 1/rh;
Transfinite Curve {{5}} = {int(n_h)} Using Progression rh;
Transfinite Curve {{6}} = {int(n_v)} Using Progression 1/rv;
Transfinite Curve {{6}} = {int(n_v)} Using Progression 1/rv;

Curve Loop(1) = {{1,2,3,4,5,6}};
Plane Surface(1) = {{1}};
Transfinite Surface {{1}} = {{1,3,4,6}};
Recombine Surface {{1}};
Physical Curve ('inlet') = {{6}};
Physical Curve ('outlet') = {{3,4,5}};
Physical Curve ('sym') = {{1}};
Physical Curve ('plate') = {{2}};
Physical Surface ('domain') = {{1}};
"""
    
    with open(output_geo, 'w') as f:
        f.write(geo_content)
    
    print(f"  [OK] Arquivo .geo criado com x_inlet={x_inlet}, H_dom={H_dom}")
    
    # Retorna os valores finais corrigidos para serem usados na nomenclatura do arquivo
    return x_inlet_final, H_dom_final

def generate_mesh(geo_file, output_su2, gmsh_path):
    """Executa GMSH para gerar malha em formato SU2"""
    
    print(f"  Gerando malha com GMSH...")
    
    try:
        # Comando GMSH: gera malha 2D e exporta para SU2
        # -2: malha 2D
        # -format su2: formato de saída
        # -o: arquivo de saída
        cmd = [
            gmsh_path,
            geo_file,
            '-2',           # Gera malha 2D
            '-format', 'su2',
            '-o', output_su2
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        
        # Verifica se o arquivo foi realmente criado
        if os.path.exists(output_su2):
            print(f"  [OK] Malha gerada: {output_su2}")
            return True
        else:
            print(f"  [X] Arquivo nao foi criado: {output_su2}")
            if result.stdout:
                print(f"  Saida GMSH: {result.stdout}")
            return False
        
    except subprocess.CalledProcessError as e:
        print(f"  [X] Erro ao gerar malha!")
        print(f"  Saida de erro: {e.stderr}")
        return False
    except FileNotFoundError:
        print(f"  [X] Erro: GMSH nao encontrado em {gmsh_path}")
        return False

def main():
    """Função principal"""
    print("\n" + "="*60)
    print("Script de Geração Automática de Malhas - GMSH")
    print("="*60 + "\n")
    
    # Encontra o GMSH
    gmsh_path = find_gmsh()
    
    if gmsh_path is None:
        print("[X] ERRO: GMSH nao encontrado!")
        print("\nPor favor, forneca o caminho completo do executavel gmsh.exe:")
        gmsh_path = input("Caminho: ").strip().strip('"')
        
        if not os.path.exists(gmsh_path):
            print(f"[X] Arquivo nao encontrado: {gmsh_path}")
            return
    
    print(f"[OK] GMSH encontrado: {gmsh_path}\n")
    
    # Define os parâmetros a serem variados
    # Baseado nas malhas existentes: d002, d004, d006, d008, d010, d012, d014
    # Formato: (x_inlet, H_dom, mesh_id)
    
    print("Escolha o modo de geração:")
    print("1. Variar apenas x_inlet (H_dom fixo em 0.03)")
    print("2. Variar apenas H_dom (x_inlet fixo em -0.07)")
    print("3. Arquivo Original")
    
    choice = input("\nEscolha (1-3): ").strip()
    
    parameters = []
    
    if choice == '1':
        # Variar x_inlet
        x_inlet_values = [-0.02, -0.04, -0.06, -0.08, -0.10, -0.12, -0.14, -0.16, -0.18, -0.20, -0.22]
        H_dom = 0.03
        
        for x_inlet in x_inlet_values:
            mesh_id = f"d{int(abs(x_inlet)*100):03d}_H{int(H_dom*100):02d}"
            parameters.append((x_inlet, H_dom, mesh_id))
    
    elif choice == '2':
        # Variar H_dom (mantendo x_inlet fixo em -0.07)
        # x_inlet = -0.0762179961597694 # Valor real
        x_inlet = -0.0763 # Valor aproximado, para evitar erros de arredondamento
        H_dom_values = [0.03, 0.05, 0.07, 0.09, 0.11, 0.13, 0.15, 0.17, 0.19, 0.21, 0.23, 0.25, 0.27, 0.29, 0.31, 0.33, 0.35, 0.37, 0.39, 0.41, 0.43, 0.45, 0.47, 0.49, 0.51, 0.53, 0.55, 0.57, 0.59, 0.61, 0.63, 0.65, 0.67, 0.69, 0.71, 0.73, 0.75, 0.77, 0.79, 0.81, 0.83, 0.85, 0.87, 0.89, 0.91, 0.93, 0.95, 0.97, 0.99]

        for h in H_dom_values:
            mesh_id = f"d{int(abs(x_inlet)*100):03d}_H{int(h*100):02d}"
            parameters.append((x_inlet, h, mesh_id))
    
    elif choice == '3':
        # Variar H_dom (mantendo x_inlet fixo em -0.07)
        x_inlet = -0.06
        H_dom = 0.03
        mesh_id = "d006_H03"
        parameters.append((x_inlet, H_dom, mesh_id))
    

    else:
        print("Opção inválida!")
        return
    
    if not parameters:
        print("Nenhum parâmetro definido!")
        return
    
    # Mostra resumo
    print(f"\n{'='*60}")
    print(f"Malhas a serem geradas: {len(parameters)}")
    print(f"{'='*60}")
    for i, (d, h, mesh_id) in enumerate(parameters, 1):
        print(f"  {i}. mesh_{mesh_id}.su2 (x_inlet={d:.4f}, H_dom={h:.4f})")
    
    # Define diretório de saída baseado no tipo de análise
    if choice == '1':
        output_dir = DIR_HORIZONTAL
        analysis_type = "Horizontal (variando x_inlet)"
    elif choice == '2':
        output_dir = DIR_VERTICAL
        analysis_type = "Vertical (variando H_dom)"
    else:
        output_dir = BASE_DIR
        analysis_type = "Combinada"
    
    # Cria diretório se não existir
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"\n[OK] Diretório criado: {output_dir}")
    
    print(f"\nTipo de análise: {analysis_type}")
    print(f"Diretório de saída: {output_dir}")
    
    # Confirmação
    response = input("\nDeseja gerar todas essas malhas? (s/n): ").strip().lower()
    if response != 's':
        print("Operação cancelada.")
        return
    
    # Gera as malhas
    success_count = 0
    fail_count = 0
    
    for i, (x_inlet, H_dom, mesh_id) in enumerate(parameters, 1):
        print(f"\n{'#'*60}")
        print(f"# Malha {i}/{len(parameters)}: mesh_{mesh_id}.su2")
        print(f"# x_inlet = {x_inlet:.4f}, H_dom = {H_dom:.4f}")
        print(f"{'#'*60}")
        
        # Cria arquivo .geo temporário e obtém valores corrigidos
        x_inlet_final, H_dom_final = create_geo_file(x_inlet, H_dom, GEO_TEMP)
        
        # Atualiza mesh_id com os valores corrigidos
        mesh_id_final = f"d{int(abs(x_inlet_final)*100):03d}_H{int(H_dom_final*100):02d}"
        print(f"  mesh_id atualizado: {mesh_id} -> {mesh_id_final}")
        
        # Gera malha com o nome atualizado no diretório correto
        output_file = os.path.join(output_dir, f"mesh_{mesh_id_final}.su2")
        success = generate_mesh(GEO_TEMP, output_file, gmsh_path)
        
        if success:
            success_count += 1
            # Remove arquivo .geo temporário
            if os.path.exists(GEO_TEMP):
                os.remove(GEO_TEMP)
        else:
            fail_count += 1
    
    # Relatório final
    print(f"\n\n{'='*60}")
    print(f"RELATORIO FINAL")
    print(f"{'='*60}")
    print(f"Total de malhas processadas: {success_count + fail_count}")
    print(f"  [OK] Sucesso: {success_count}")
    print(f"  [X] Falhas: {fail_count}")
    print(f"{'='*60}\n")
    
    if success_count > 0:
        print("As malhas foram geradas com sucesso!")
        print("Agora voce pode executar o script run_su2_batch.py para processar todas.")

if __name__ == "__main__":
    main()

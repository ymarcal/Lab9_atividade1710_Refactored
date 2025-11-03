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
DIR_REFINE = os.path.join(BASE_DIR, "Analise_Refinada")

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

def create_geo_file(x_inlet, H_dom, output_geo, ref):
    """Cria arquivo .geo com parâmetros especificados"""

    # Cálculo de x_inlet corrigido (progressão horizontal)
    rh=1.12
    lh0=0.06*(rh-1)/((rh**(np.floor(25*ref)))-1)
    print(f"lh0 = {lh0}")
    n_h = np.floor(np.log(-(x_inlet/lh0)*(rh-1) + 1)/np.log(rh))
    print(f"n_h = {n_h}")
    
    # Cálculo de H_dom corrigido (progressão vertical)
    rv=1.2
    lv0=0.03*(rv-1)/((rv**(np.floor(65*ref)))-1)  # Comprimento inicial vertical (baseado no comprimento da placa)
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

Transfinite Curve {{1}} = {int(np.floor(n_h*ref))} Using Progression 1/rh; 
Transfinite Curve {{2}} = {np.floor(41*ref)} Using Progression rh;
Transfinite Curve {{3}} = {int(np.floor(n_h*ref))} Using Progression rv;
Transfinite Curve {{3}} = {int(np.floor(n_v*ref))} Using Progression rv;
Transfinite Curve {{4}} = {np.floor(41*ref)} Using Progression 1/rh;
Transfinite Curve {{5}} = {int(np.floor(n_h*ref))} Using Progression rh;
Transfinite Curve {{6}} = {int(np.floor(n_h*ref))} Using Progression 1/rv;
Transfinite Curve {{6}} = {int(np.floor(n_h*ref))} Using Progression 1/rv;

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
    
    parameters = []
    # x_inlet = -0.0762179961597694 # Valor real
    x_inlet = -0.0763 # Valor aproximado, para evitar erros de arredondamento
    # H_dom = 0.4622137298403699
    H_dom = 0.463
    refinements = [0.25, 0.5, 1, 2, 3, 4]
    for refinement in refinements:
        mesh_id = f"d007_H46_ref{int(refinement*100):03d}"
        parameters.append((x_inlet, H_dom, mesh_id, refinement))
    

    # Mostra resumo
    print(f"\n{'='*60}")
    print(f"Malhas a serem geradas: {len(parameters)}")
    print(f"{'='*60}")
    for i, (d, h, mesh_id, ref) in enumerate(parameters, 1):
        print(f"  {i}. mesh_{mesh_id}.su2 (x_inlet={d:.4f}, H_dom={h:.4f}, ref={ref})")

    output_dir = DIR_REFINE
    analysis_type = "Refinada"
    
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
    
    for i, (x_inlet, H_dom, mesh_id, ref) in enumerate(parameters, 1):
        print(f"\n{'#'*60}")
        print(f"# Malha {i}/{len(parameters)}: mesh_{mesh_id}.su2")
        print(f"# x_inlet = {x_inlet:.4f}, H_dom = {H_dom:.4f}")
        print(f"{'#'*60}")
        
        # Cria arquivo .geo temporário e obtém valores corrigidos
        x_inlet_final, H_dom_final = create_geo_file(x_inlet, H_dom, GEO_TEMP, ref)
        
        # Atualiza mesh_id com os valores corrigidos
        mesh_id_final = f"d{int(abs(x_inlet_final)*100):03d}_H{int(H_dom_final*100):02d}_ref{int(ref*100):03d}"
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

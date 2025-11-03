from read_vtu import read_vtu
from numpy import log, average, trapz, interp, abs as npabs

def make_dfs(files):
    dfs = []
    for file in files:
        vtu_file = "Analise_Refinada/" + file + ".vtu"
        df = read_vtu(vtu_file)

        # Ordenar por coordenada X para garantir integração correta
        df = df.sort_values('X').reset_index(drop=True)
        
        # df.to_csv(file + ".csv")
        dfs.append(df)
    return dfs

# Calcular Cd usando integração: Cd = (1/L) * integral(Cf(x) dx)
# f1, f2, f3 agora representam o coeficiente de arrasto Cd
def calcular_cd(df):
    x = df['X'].values
    cf = df['Skin_Friction_Coefficient[0]'].values
    L = x.max() - x.min()  # Comprimento da placa
    integral_cf = trapz(cf, x)  # Integração numérica usando regra dos trapézios
    cd = integral_cf / L
    return cd

## Analise de Refinamento (Item 2)

dfs = make_dfs(["surface_flow_ref4", "surface_flow_ref3", "surface_flow_ref2"])
f1 = calcular_cd(dfs[0])
f2 = calcular_cd(dfs[1])
f3 = calcular_cd(dfs[2])

print(f"\nCoeficientes de Arrasto (Cd):")
print(f"Cd_ref2 (malha fina)   = {f1:.6e}")
print(f"Cd_ref3 (malha média)  = {f2:.6e}")
print(f"Cd_ref4 (malha grossa) = {f3:.6e}")

r=2
Fs = 1.25
p = log((f3-f2)/(f2-f1))/log(r)
f_inf = f1 + (f1-f2)/(r**p - 1)

e_12 = (f1-f2)/f1
GCI_fine = Fs * abs(e_12) / (r**p - 1)

e_23 = (f2-f3)/f2
GCI_medium = Fs * abs(e_23) / (r**p - 1)


assymptotic_test = GCI_fine * (r**p)/ GCI_medium

print(f"assymptotic_test = {assymptotic_test}")
print(f"Discrepancy = {abs(assymptotic_test - 1)*100}%")



## Analise de Blasius (Item 3)

dfs_blasius = make_dfs(["flow_ref4", "flow_ref3", "flow_ref2"])
Re = 1307808.549
Cd_blasius = 1.328/Re**0.5
print(f"Cd_blasius = {Cd_blasius}")

diff_Cd_fine = (f1 - Cd_blasius)/Cd_blasius
diff_Cd_medium = (f2 - Cd_blasius)/Cd_blasius
diff_Cd_coarse = (f3 - Cd_blasius)/Cd_blasius

print(f"diff_Cd_fine = {diff_Cd_fine*100:.2f}%")
print(f"diff_Cd_medium = {diff_Cd_medium*100:.2f}%")
print(f"diff_Cd_coarse = {diff_Cd_coarse*100:.2f}%")

BL_blasius = 5*0.3048/Re**0.5

v_inf = 0.2*(1.4*287*297.62)**0.5
vx = 0.99*v_inf

print(f"\nv_inf = {v_inf:.4f} m/s")
print(f"vx = {vx:.4f} m/s (0.99 * v_inf)")
print(f"BL_blasius (δ) = {BL_blasius:.6f} m")

# Encontrar y onde v(y) = vx em x = 0.3048
x_target = 0.3048
tolerance = 0.001  # Tolerância para encontrar pontos próximos a x_target

def encontrar_y_para_vx(df, x_target, vx, tolerance=0.001):
    """
    Encontra a coordenada y onde Velocity[0] = vx na posição x = x_target
    usando interpolação linear.
    """
    # Filtrar pontos próximos a x_target
    df_filtered = df[npabs(df['X'] - x_target) < tolerance].copy()
    
    if len(df_filtered) == 0:
        return None
    
    # Ordenar por Y
    df_filtered = df_filtered.sort_values('Y').reset_index(drop=True)
    
    y_values = df_filtered['Y'].values
    vx_values = df_filtered['Velocity[0]'].values
    
    # Verificar se vx está dentro do intervalo de velocidades
    if vx < vx_values.min() or vx > vx_values.max():
        return None
    
    # Interpolar para encontrar y onde Velocity[0] = vx
    y_interp = interp(vx, vx_values, y_values)
    
    return y_interp

print(f"\n--- Espessura da Camada Limite em x = {x_target} m ---")

y_fine = encontrar_y_para_vx(dfs_blasius[2], x_target, vx, tolerance)
y_medium = encontrar_y_para_vx(dfs_blasius[1], x_target, vx, tolerance)
y_coarse = encontrar_y_para_vx(dfs_blasius[0], x_target, vx, tolerance)

print(f"\nMalha fina (ref2):   y = {y_fine:.6f} m (onde v = {vx:.4f} m/s)")
print(f"Malha média (ref3):  y = {y_medium:.6f} m (onde v = {vx:.4f} m/s)")
print(f"Malha grossa (ref4): y = {y_coarse:.6f} m (onde v = {vx:.4f} m/s)")

# Comparação com solução de Blasius
if y_fine is not None:
    diff_BL_fine = (y_fine - BL_blasius) / BL_blasius
    print(f"\nDiferença malha fina vs Blasius: {diff_BL_fine*100:.2f}%")
if y_medium is not None:
    diff_BL_medium = (y_medium - BL_blasius) / BL_blasius
    print(f"Diferença malha média vs Blasius: {diff_BL_medium*100:.2f}%")
if y_coarse is not None:
    diff_BL_coarse = (y_coarse - BL_blasius) / BL_blasius
    print(f"Diferença malha grossa vs Blasius: {diff_BL_coarse*100:.2f}%")


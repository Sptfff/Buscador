import requests
from bs4 import BeautifulSoup
import json

def cargar_diccionario():
    """Carga el diccionario de personajes desde el archivo JSON"""
    try:
        with open('diccionario.JSON', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print("Advertencia: No se encontró el archivo diccionario.JSON")
        return {}

def obtener_variantes(nombre_producto, diccionario):
    """
    Obtiene todas las variantes de nombre para un personaje dado.
    Retorna una lista con el nombre original y todas sus variantes.
    """
    variantes = [nombre_producto.lower()]
    
    # Buscar en el diccionario
    for personaje, datos in diccionario.items():
        # Verificar si el nombre buscado coincide con alguna clave o variante
        nombres_a_verificar = [
            personaje.lower(),
            datos.get('nombre_original', '').lower(),
            datos.get('nombre_latino', '').lower(),
            datos.get('nombre_españa', '').lower()
        ]
        
        # Agregar aliases
        if 'aliases' in datos:
            nombres_a_verificar.extend([alias.lower() for alias in datos['aliases']])
        
        # Si encontramos coincidencia, agregamos todas las variantes
        if any(nombre_producto.lower() in nombre for nombre in nombres_a_verificar if nombre):
            variantes.append(personaje.lower())
            if datos.get('nombre_latino') and datos['nombre_latino'] != 'Iguales':
                variantes.append(datos['nombre_latino'].lower())
            if datos.get('nombre_españa') and datos['nombre_españa'] != 'Iguales':
                variantes.append(datos['nombre_españa'].lower())
            if 'aliases' in datos:
                variantes.extend([alias.lower() for alias in datos['aliases']])
            break
    
    # Eliminar duplicados manteniendo el orden
    return list(dict.fromkeys(variantes))

def buscar_producto(nombre_producto, filtro=None, max_resultados=3):
    base_url = "https://tiendapanini.cl"
    search_url = f"{base_url}/catalogsearch/result/?q={nombre_producto.replace(' ', '+')}"

    # Cargar diccionario de variantes
    diccionario = cargar_diccionario()
    variantes = obtener_variantes(nombre_producto, diccionario)
    
    # Obtener variantes del filtro si existe
    variantes_filtro = []
    if filtro:
        variantes_filtro = obtener_variantes(filtro, diccionario)
    
    print(f"Buscando: {nombre_producto}")
    if len(variantes) > 1:
        print(f"Incluyendo variantes: {', '.join(variantes[1:])}")
    if filtro:
        print(f"Filtro: {filtro}")
        if len(variantes_filtro) > 1:
            print(f"Incluyendo variantes del filtro: {', '.join(variantes_filtro[1:])}")
    print("-" * 60)

    # Obtener página de resultados
    resp = requests.get(search_url, timeout=10)
    if resp.status_code != 200:
        print("No se pudo acceder al sitio.")
        return

    soup = BeautifulSoup(resp.text, "html.parser")

    # Buscar tarjetas de producto en la página de resultados
    productos = soup.select(".product-item-info a.product-item-link")

    print(f"DEBUG: Se encontraron {len(productos)} productos en la página")
    if productos and len(productos) > 0:
        print(f"DEBUG: Primer producto de ejemplo: '{productos[0].get_text(strip=True)}'")

    if not productos:
        print("Producto no encontrado")
        return

        # Filtrar productos usando variantes del diccionario
    productos_con_filtro = []  # Productos que cumplen búsqueda Y filtro
    productos_solo_busqueda = []  # Productos que solo cumplen búsqueda
    
    print(f"DEBUG: Variantes de búsqueda: {variantes}")
    if filtro:
        print(f"DEBUG: Variantes de filtro: {variantes_filtro}")
    
    for producto in productos:
        nombre_en_resultado = producto.get_text(strip=True).lower()
        
        # Verificar si el producto contiene alguna de las variantes
        # Para frases, verificamos que todas las palabras clave estén presentes
        cumple_busqueda = False
        for variante in variantes:
            # Si la variante tiene múltiples palabras, verificar que todas estén presentes
            palabras_variante = variante.split()
            if len(palabras_variante) > 1:
                # Verificar que todas las palabras clave estén en el nombre
                if all(palabra in nombre_en_resultado for palabra in palabras_variante):
                    cumple_busqueda = True
                    break
            else:
                # Para palabras simples, búsqueda normal
                if variante in nombre_en_resultado:
                    cumple_busqueda = True
                    break
        
        # Si no cumple con la búsqueda principal, pasar al siguiente
        if not cumple_busqueda:
            continue
        
        # Si hay filtro, verificar si también cumple con él
        if filtro:
            cumple_filtro = False
            for variante_filtro in variantes_filtro:
                # Mismo enfoque para el filtro
                palabras_filtro = variante_filtro.split()
                if len(palabras_filtro) > 1:
                    if all(palabra in nombre_en_resultado for palabra in palabras_filtro):
                        cumple_filtro = True
                        break
                else:
                    if variante_filtro in nombre_en_resultado:
                        cumple_filtro = True
                        break
            
            if cumple_filtro:
                productos_con_filtro.append(producto)
            else:
                productos_solo_busqueda.append(producto)
        else:
            # Si no hay filtro, todos van a la lista de solo búsqueda
            productos_solo_busqueda.append(producto)
    
    print(f"DEBUG: Productos con filtro: {len(productos_con_filtro)}")
    print(f"DEBUG: Productos solo búsqueda: {len(productos_solo_busqueda)}")

    # Priorizar productos con filtro, luego completar con los de solo búsqueda
    productos_a_procesar = productos_con_filtro + productos_solo_busqueda

    if not productos_a_procesar:
        print("No se encontraron resultados que coincidan con las variantes.")
        return

    # Limitar a max_resultados
    productos_a_procesar = productos_a_procesar[:max_resultados]
    
    print(f"Se encontraron {len(productos_a_procesar)} resultado(s):\n")

    # Procesar cada producto encontrado
    for idx, producto_link in enumerate(productos_a_procesar, 1):
        producto_url = producto_link.get("href")

    # Procesar cada producto encontrado
    for idx, producto_link in enumerate(productos_a_procesar, 1):
        producto_url = producto_link.get("href")

        # Obtener página del producto
        resp_prod = requests.get(producto_url, timeout=10)
        if resp_prod.status_code != 200:
            print(f"No se pudo obtener información del producto {idx}.")
            continue

        prod_soup = BeautifulSoup(resp_prod.text, "html.parser")

        # Nombre del producto
        nombre = prod_soup.select_one("h1.page-title span")
        nombre = nombre.get_text(strip=True) if nombre else "No disponible"

        # Código / SKU (común en Magento con itemprop o etiqueta SKU)
        sku = prod_soup.select_one('[itemprop="sku"]')
        sku = sku.get_text(strip=True) if sku else "No disponible"

        # Precio
        # Magento suele usar itemprop="price" o clases como .price-wrapper
        precio = prod_soup.select_one('[itemprop="price"], .price')
        precio = precio.get_text(strip=True) if precio else "No disponible"

        print(f"═══════════════════ RESULTADO {idx} ═══════════════════")
        print(f"Nombre del producto: {nombre}")
        print(f"Código/SKU: {sku}")
        print(f"Precio: {precio}")
        print(f"URL: {producto_url}")
        print()

# -----------------------
# EJEMPLO DE USO:
# Cambia el texto para probar con otro nombre y opcionalmente un filtro
# -----------------------
# Ejemplo 1: Buscar Spider-Man (incluirá "Hombre Araña" automáticamente)
buscar_producto("white black blood", filtro="moon knight")

# Ejemplo 2: Buscar con filtro adicional
# buscar_producto("Spider-Man", filtro="matanza")

# Ejemplo 3: Buscar por variante en español
# buscar_producto("Hombre Araña")

# Ejemplo 4: Buscar otro personaje
# buscar_producto("Wolverine")
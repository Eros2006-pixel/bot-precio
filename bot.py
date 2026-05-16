import discord
from discord.ext import commands
from discord import app_commands
import aiohttp
import os
import math

TOKEN = os.environ.get('TOKEN')

# ==========================================
# CONFIGURACIÓN DE CANALES
# ==========================================
ID_CANAL_PRECIOS    = 1504864730672529669
ID_CANAL_REFINERIA  = 1504865172328812728

# ==========================================
# CIUDADES DEL CONTINENTE ROYAL (sin Caerleon ni Mercado Negro)
# ==========================================
CIUDADES = [
    "Bridgewatch",
    "Fort Sterling",
    "Lymhurst",
    "Martlock",
    "Thetford",
]

# ==========================================
# NOMBRES DE CIUDADES EN LA API
# ==========================================
CIUDADES_API = {
    "Bridgewatch":  "Bridgewatch",
    "Fort Sterling": "Fort Sterling",
    "Lymhurst":     "Lymhurst",
    "Martlock":     "Martlock",
    "Thetford":     "Thetford",
}

# ==========================================
# TIERS Y ENCANTAMIENTOS
# ==========================================
TIERS = ["T2", "T3", "T4", "T5", "T6", "T7", "T8"]
ENCANTAMIENTOS = ["0", "1", "2", "3", "4"]
CALIDADES = ["Normal", "Buena", "Sobresaliente", "Excelente", "Obra maestra"]
CALIDAD_NUM = {"Normal": 1, "Buena": 2, "Sobresaliente": 3, "Excelente": 4, "Obra maestra": 5}

# ==========================================
# MATERIALES DE REFINERÍA
# ==========================================
MATERIALES_REFINERIA = {
    # Telas
    "Tela": {
        "api_name": "CLOTH",
        "raw": "FIBER",
        "raw_name": "Fibra",
        "ratio": {2: (2,1), 3: (2,1), 4: (2,1), 5: (2,1), 6: (2,1), 7: (2,1), 8: (2,1)},
    },
    # Cuero
    "Cuero": {
        "api_name": "LEATHER",
        "raw": "HIDE",
        "raw_name": "Piel",
        "ratio": {2: (2,1), 3: (2,1), 4: (2,1), 5: (2,1), 6: (2,1), 7: (2,1), 8: (2,1)},
    },
    # Madera
    "Tabla": {
        "api_name": "PLANKS",
        "raw": "WOOD",
        "raw_name": "Madera",
        "ratio": {2: (2,1), 3: (2,1), 4: (2,1), 5: (2,1), 6: (2,1), 7: (2,1), 8: (2,1)},
    },
    # Piedra
    "Bloque de Piedra": {
        "api_name": "STONEBLOCK",
        "raw": "ROCK",
        "raw_name": "Roca",
        "ratio": {2: (2,1), 3: (2,1), 4: (2,1), 5: (2,1), 6: (2,1), 7: (2,1), 8: (2,1)},
    },
    # Metal
    "Barra de Metal": {
        "api_name": "METALBAR",
        "raw": "ORE",
        "raw_name": "Mineral",
        "ratio": {2: (2,1), 3: (2,1), 4: (2,1), 5: (2,1), 6: (2,1), 7: (2,1), 8: (2,1)},
    },
}

# Prefijos de tier para la API de Albion
TIER_PREFIX = {
    "T2": "T2_", "T3": "T3_", "T4": "T4_",
    "T5": "T5_", "T6": "T6_", "T7": "T7_", "T8": "T8_"
}

TIER_NUM = {"T2": 2, "T3": 3, "T4": 4, "T5": 5, "T6": 6, "T7": 7, "T8": 8}

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree


# ==========================================
# FUNCIÓN: OBTENER PRECIOS DE LA API
# ==========================================
async def get_prices(item_id: str, qualities: str = "1,2,3,4,5"):
    ciudades_str = ",".join(CIUDADES)
    url = f"https://west.albion-online-data.com/api/v2/stats/prices/{item_id}?locations={ciudades_str}&qualities={qualities}"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status == 200:
                return await resp.json()
    return []


# ==========================================
# AUTOCOMPLETADO GENÉRICO PARA ITEMS
# ==========================================
ITEMS_CACHE = []

async def cargar_items():
    global ITEMS_CACHE
    url = "https://raw.githubusercontent.com/broderickhyman/ao-bin-dumps/master/formatted/items.json"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    ITEMS_CACHE = [(item.get("LocalizedNames", {}).get("ES-ES", item["UniqueName"]), item["UniqueName"]) for item in data if item.get("LocalizedNames", {}).get("ES-ES")]
                    print(f"✅ {len(ITEMS_CACHE)} items cargados para autocompletado")
    except Exception as e:
        print(f"❌ Error cargando items: {e}")

async def autocomplete_item(interaction: discord.Interaction, current: str):
    if not current:
        return []
    current_lower = current.lower()
    resultados = [
        app_commands.Choice(name=nombre[:100], value=uid[:100])
        for nombre, uid in ITEMS_CACHE
        if current_lower in nombre.lower()
    ][:25]
    return resultados


# ==========================================
# AUTOCOMPLETADO PARA MATERIALES DE REFINERÍA
# ==========================================
async def autocomplete_material(interaction: discord.Interaction, current: str):
    opciones = list(MATERIALES_REFINERIA.keys())
    return [
        app_commands.Choice(name=m, value=m)
        for m in opciones
        if current.lower() in m.lower()
    ][:25]


# ==========================================
# COMANDO /precio
# ==========================================
@tree.command(name="precio", description="Consulta el precio de un item en todos los mercados del Royal")
@app_commands.describe(
    item="Nombre del item a buscar",
    tier="Tier del item (T2-T8)",
    encantamiento="Nivel de encantamiento (0-4)",
    calidad="Calidad del item"
)
@app_commands.autocomplete(item=autocomplete_item)
@app_commands.choices(
    tier=[app_commands.Choice(name=t, value=t) for t in TIERS],
    encantamiento=[app_commands.Choice(name=f"Encantamiento {e}", value=e) for e in ENCANTAMIENTOS],
    calidad=[app_commands.Choice(name=c, value=c) for c in CALIDADES]
)
async def precio(
    interaction: discord.Interaction,
    item: str,
    tier: str,
    encantamiento: str,
    calidad: str
):
    # Verificar canal
    if interaction.channel_id != ID_CANAL_PRECIOS:
        canal = interaction.guild.get_channel(ID_CANAL_PRECIOS)
        return await interaction.response.send_message(
            f"❌ Este comando solo funciona en {canal.mention if canal else '#precios'}.",
            ephemeral=True
        )

    await interaction.response.defer()

    # Construir item_id para la API
    enc_suffix = f"@{encantamiento}" if encantamiento != "0" else ""
    item_id = f"{tier}_{item}{enc_suffix}"
    calidad_num = CALIDAD_NUM[calidad]

    data = await get_prices(item_id, qualities=str(calidad_num))

    if not data:
        return await interaction.followup.send("❌ No se encontraron precios para ese item. Verifica el nombre.")

    # Nombre legible
    nombre_item = item.replace("_", " ").title()
    enc_texto = f" +{encantamiento}" if encantamiento != "0" else ""

    embed = discord.Embed(
        title=f"📊 {tier} {nombre_item}{enc_texto} — {calidad}",
        description="Precios en el Continente Royal",
        color=0xF1C40F
    )

    encontrado = False
    for ciudad in CIUDADES:
        precio_ciudad = next((p for p in data if p["city"] == ciudad), None)
        if precio_ciudad and precio_ciudad.get("sell_price_min", 0) > 0:
            encontrado = True
            sell = f"{precio_ciudad['sell_price_min']:,}"
            buy  = f"{precio_ciudad['buy_price_max']:,}"
            embed.add_field(
                name=f"🏙️ {ciudad}",
                value=f"**Venta:** {sell} plata\n**Compra:** {buy} plata",
                inline=True
            )
        else:
            embed.add_field(
                name=f"🏙️ {ciudad}",
                value="Sin datos",
                inline=True
            )

    if not encontrado:
        embed.description = "⚠️ No hay datos de precios disponibles. Puede que el item no tenga ese tier/encantamiento."

    embed.set_footer(text="Fuente: Albion Online Data Project • West Server")
    await interaction.followup.send(embed=embed)


# ==========================================
# COMANDO /refineria
# ==========================================
@tree.command(name="refineria", description="Calcula costos y ganancias de refinería en Albion")
@app_commands.describe(
    material="Material a refinar",
    tier="Tier del material",
    encantamiento="Nivel de encantamiento (0-4)",
    cantidad="Cantidad de material refinado que deseas obtener"
)
@app_commands.autocomplete(material=autocomplete_material)
@app_commands.choices(
    tier=[app_commands.Choice(name=t, value=t) for t in TIERS],
    encantamiento=[app_commands.Choice(name=f"Encantamiento {e}", value=e) for e in ENCANTAMIENTOS],
)
async def refineria(
    interaction: discord.Interaction,
    material: str,
    tier: str,
    encantamiento: str,
    cantidad: int
):
    # Verificar canal
    if interaction.channel_id != ID_CANAL_REFINERIA:
        canal = interaction.guild.get_channel(ID_CANAL_REFINERIA)
        return await interaction.response.send_message(
            f"❌ Este comando solo funciona en {canal.mention if canal else '#refineria'}.",
            ephemeral=True
        )

    if material not in MATERIALES_REFINERIA:
        return await interaction.response.send_message(
            "❌ Material no reconocido. Usa el autocompletado para seleccionar uno válido.",
            ephemeral=True
        )

    await interaction.response.defer()

    mat_info = MATERIALES_REFINERIA[material]
    tier_num  = TIER_NUM[tier]
    enc_suffix = f"@{encantamiento}" if encantamiento != "0" else ""

    # IDs para la API
    raw_id      = f"T{tier_num}_{mat_info['raw']}{enc_suffix}"
    refined_id  = f"T{tier_num}_{mat_info['api_name']}{enc_suffix}"
    # Para refinar también se necesita el refinado del tier anterior
    raw_prev_id = f"T{tier_num - 1}_{mat_info['api_name']}" if tier_num > 2 else None

    # Obtener precios
    raw_data     = await get_prices(raw_id)
    refined_data = await get_prices(refined_id)
    prev_data    = await get_prices(raw_prev_id) if raw_prev_id else []

    # Ratio: 2 materiales raw + 1 refinado anterior = 1 refinado (Albion estándar)
    # Para T2: solo 2 raw = 1 refinado
    ratio_raw  = 2
    ratio_prev = 1 if tier_num > 2 else 0

    # Cuántos raw necesitamos para "cantidad" refinados
    raw_necesario  = cantidad * ratio_raw
    prev_necesario = cantidad * ratio_prev

    enc_texto = f" +{encantamiento}" if encantamiento != "0" else ""
    nombre_raw     = f"{tier} {mat_info['raw_name']}{enc_texto}"
    nombre_refined = f"{tier} {material}{enc_texto}"
    nombre_prev    = f"T{tier_num-1} {material}" if tier_num > 2 else None

    embed = discord.Embed(
        title=f"⚗️ Refinería — {nombre_refined}",
        description=f"Para obtener **{cantidad}x {nombre_refined}** necesitas:\n"
                    f"• **{raw_necesario}x** {nombre_raw}\n"
                    + (f"• **{prev_necesario}x** {nombre_prev}\n" if nombre_prev else ""),
        color=0x3498DB
    )

    for ciudad in CIUDADES:
        raw_precio    = next((p for p in raw_data    if p["city"] == ciudad and p.get("sell_price_min", 0) > 0), None)
        refined_precio = next((p for p in refined_data if p["city"] == ciudad and p.get("sell_price_min", 0) > 0), None)
        prev_precio   = next((p for p in prev_data   if p["city"] == ciudad and p.get("sell_price_min", 0) > 0), None) if prev_data else None

        if raw_precio:
            costo_raw  = raw_precio["sell_price_min"] * raw_necesario
            costo_prev = (prev_precio["sell_price_min"] * prev_necesario) if prev_precio and prev_necesario > 0 else 0
            costo_total = costo_raw + costo_prev

            venta_refinado = refined_precio["sell_price_min"] * cantidad if refined_precio else 0
            ganancia = venta_refinado - costo_total

            ganancia_texto = f"+{ganancia:,} ✅" if ganancia > 0 else f"{ganancia:,} ❌"

            valor = (
                f"🪨 Raw: {costo_raw:,}\n"
                + (f"⚗️ Prev: {costo_prev:,}\n" if prev_necesario > 0 else "")
                + f"💰 Venta: {venta_refinado:,}\n"
                f"📈 Ganancia: {ganancia_texto}"
            )
        else:
            valor = "Sin datos"

        embed.add_field(name=f"🏙️ {ciudad}", value=valor, inline=True)

    embed.set_footer(text="Fuente: Albion Online Data Project • West Server")
    await interaction.followup.send(embed=embed)


# ==========================================
# EVENTOS
# ==========================================
@bot.event
async def on_ready():
    print(f'''
    ===========================================
    ALBION BOT - GLADIADORES GL
    Iniciado como: {bot.user.name}
    Canal precios:   {ID_CANAL_PRECIOS}
    Canal refinería: {ID_CANAL_REFINERIA}
    ===========================================
    ''')
    await cargar_items()
    await tree.sync()
    print("✅ Slash commands sincronizados")


bot.run(TOKEN)

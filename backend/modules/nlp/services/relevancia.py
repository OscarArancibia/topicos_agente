"""
Evalúa si un texto es apto para el clasificador de incidentes de red.

El modelo siempre devuelve alguna categoría. Si ningún término del texto pertenece al
vocabulario aprendido, el vector TF-IDF queda vacío y la salida es solo el sesgo del
modelo (la misma categoría y probabilidad para cualquier texto). Ese caso se marca como
sin relación; una probabilidad baja con pocos términos se marca como poco concluyente.
"""

# Por debajo de esta probabilidad la categoría se presenta como poco concluyente.
# Con 6 clases, la salida sin términos reconocidos ronda 0,26.
UMBRAL_CONFIANZA = 0.35

MENSAJES = {
    'sin_relacion': ('El texto no parece describir un incidente de red: ninguna de sus palabras aparece en el '
                     'vocabulario del modelo. Describe síntomas de la red, por ejemplo: "el wifi se desconecta" '
                     'o "no me asigna IP el DHCP".'),
    'baja_confianza': ('El modelo reconoce pocas señales en el texto y la categoría es poco concluyente. '
                       'Añade detalles del síntoma, el equipo o el servicio afectado.'),
    'adecuada': None,
}


def evaluar_relevancia(probabilidad: float, caracteristicas_tfidf: list) -> dict:
    terminos = len(caracteristicas_tfidf)
    if terminos == 0:
        nivel = 'sin_relacion'
    elif probabilidad < UMBRAL_CONFIANZA:
        nivel = 'baja_confianza'
    else:
        nivel = 'adecuada'
    return {'nivel': nivel, 'terminos_reconocidos': terminos, 'mensaje': MENSAJES[nivel]}

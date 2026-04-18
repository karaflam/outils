from numpy import asarray
from PIL import Image

def hide(msg, image_name):
    image = Image.open(image_name)
    data = asarray(image).copy()
    
    final_msg = ""
    for letter in msg:
        position = ord(letter)
        binaire = bin(position)[2:]
        while len(binaire) < 8:
            binaire = "0" + binaire
        final_msg += binaire

    longueur_msg = len(final_msg)
    binaire = bin(longueur_msg)[2:]
    while len(binaire) < 16:
        binaire = "0" + binaire
    result_msg = binaire + final_msg

    y = 0
    tour = 0
    for line in data:
        x = 0
        for colonne in line:
            rgb = 0
            for couleur in colonne:
                if tour >= len(result_msg):  
                    break
                    
                valeur = data[y][x][rgb]
                binaire = bin(valeur)[2:]
                binaire_list = list(binaire) 
                del binaire_list[-1]
                binaire_list.append(result_msg[tour])
                decimal = int("".join(binaire_list), 2)
                data[y][x][rgb] = decimal
                tour += 1
                rgb += 1
            
            if tour >= len(result_msg):
                break
            x += 1
            
        if tour >= len(result_msg):
            break
        y += 1
        
    new_image = Image.fromarray(data)
    output_name = "stegano_" + image_name.rsplit('.', 1)[0] + ".png"
    new_image.save(output_name)
    print(f"Message caché: {len(msg)} caractères, {len(result_msg)} bits")


def reveal(image_name):
    image = Image.open(image_name)
    data = asarray(image).copy()

    y = 0
    tour = 0
    taille = ""
    message = ""
    taille_new = None  
    
    for line in data:
        x = 0
        for colonne in line:
            rgb = 0
            for couleur in colonne:
                valeur = data[y][x][rgb]
                binaire = bin(valeur)[2:]
                last = binaire[-1]
                
                if tour < 16:
                    taille += last
                elif tour == 16:  
                    taille_new = int(taille, 2)
                    message += last  
                elif tour > 16 and tour - 16 < taille_new:  
                    message += last
                
                tour += 1
                rgb += 1
                
                if taille_new and tour - 16 >= taille_new:
                    break
                    
            if taille_new and tour - 16 >= taille_new:
                break
            x += 1
            
        if taille_new and tour - 16 >= taille_new:
            break
        y += 1
    
    
    octet = []
    for i in range(len(message) // 8):
        octet.append(message[i*8:(i+1)*8])
    
    result = ""
    for oct in octet:
        index = int(oct, 2)
        lettre_ascii = chr(index)
        result += lettre_ascii
    
    print("Message caché:", result)
    return result



import random

from .attributes import AttributeGenerator
from .positions import PositionGenerator
from .playing_styles import PlayingStyleGenerator
from .ability import AbilityGenerator
from .potential import PotentialGenerator
from .player_validation import validate_generated_player


NAME_POOLS = {
    "Nigeria": (["Chinedu","Tunde","Ifeanyi","Emeka","Oluwaseun","Kelechi","Seyi","Uche","Obinna","Chibuzo","Femi","Nnamdi","Ibrahim","Musa","Adewale","David","Samuel","Ebuka","Tochukwu","Ayo"], ["Okafor","Adeyemi","Ibrahim","Nwosu","Eze","Balogun","Obi","Afolayan","Olawale","Udo","Chukwu","Mohammed","Onyeka","Bello","Okechukwu","Akinyemi","Nwachukwu","Sule","Ogunleye","Iheanacho"]),
    "Ghana": (["Kwame","Kofi","Yaw","Kojo","Nana","Abdul","Joseph","Daniel","Michael","Kwesi","Samuel","Yawson","Bright","Emmanuel","Richmond","Kelvin","Ibrahim","Francis","Godfred","Prince"], ["Mensah","Boateng","Asante","Owusu","Ofori","Agyemang","Appiah","Antwi","Boadu","Addo","Frimpong","Amankwah","Quaye","Acheampong","Tetteh","Darko","Kwarteng","Sarpong","Nyarko","Adjei"]),
    "Senegal": (["Mamadou","Ibrahima","Ousmane","Cheikh","Pape","Moussa","Lamine","Abdoulaye","Sadio","Ismaila","Aliou","Bamba","Idrissa","Amadou","Malick","Habib","Birame","Seydou","Moustapha","Boubacar"], ["Diop","Ndiaye","Fall","Sarr","Ba","Diallo","Gueye","Faye","Kane","Cisse","Sow","Camara","Mbaye","Dieng","Thiam","Sy","Seck","Gomis","Wade","Sakho"]),
    "Morocco": (["Youssef","Achraf","Amine","Hamza","Ayoub","Zakaria","Omar","Bilal","Anas","Mehdi","Rayan","Ismail","Yassine","Soufiane","Nabil","Tarik","Adil","Hicham","Karim","Reda"], ["El Amrani","Bennani","Alaoui","Idrissi","Bouzid","Haddad","Amrabat","Ziyech","Berrada","Chakir","Mansouri","Fathi","Tazi","Lamrani","Belkadi","Ouahbi","Saidi","Khalfi","Naciri","Rami"]),
    "Egypt": (["Omar","Ahmed","Mohamed","Mostafa","Mahmoud","Youssef","Karim","Amr","Hossam","Tarek","Ziad","Mina","Hany","Khaled","Ali","Seif","Adel","Mazen","Bassem","Ibrahim"], ["Hassan","Mahmoud","Ibrahim","Fathy","Gamal","Abdelrahman","Mostafa","Said","Farouk","Salem","Nassar","Kamel","Soliman","Rashad","Mansour","Younes","Khalil","Ezzat","Hegazy","Shawky"]),
    "South Africa": (["Sipho","Thabo","Lebo","Sibusiso","Lungelo","Bongani","Themba","Mandla","Kagiso","Tshepo","Lutho","Andile","Buhle","Nkosinathi","Aphiwe","Lwazi","Musa","Siyabonga","Khaya","Mthokozisi"], ["Nkosi","Dlamini","Mokoena","Ndlovu","Khumalo","Mthembu","Mahlangu","Zulu","Molefe","Mabena","Cele","Maseko","Ngcobo","Pillay","Naidoo","van der Merwe","Botha","Mokoena","Mthethwa","Sithole"]),
    "Cameroon": (["Jean","Samuel","André","Franck","Christian","Eric","Junior","Patrick","Fabrice","Emmanuel","Yannick","Brice","Arnaud","Joel","Kevin","Nicolas","Gaël","Serge","Loïc","Martin"], ["Mbekeli","Tchouameni","Ngannou","Nsame","Etoundi","Aboubakar","Mbia","Fokou","Nana","Onana","Ekambi","Moumi","Toko","Kamdem","Biya","Kotto","Ewane","Manga","Moukoko","Nlend"]),
    "Ivory Coast": (["Yaya","Kader","Seydou","Wilfried","Franck","Gervais","Serge","Ibrahim","Jean-Philippe","Nicolas","Christian","Adama","Ismael","Oumar","Karim","Lacina","Mory","Cheick","Abdou","Brahima"], ["Kouassi","Traore","Koné","Diallo","Bamba","Doumbia","Touré","Fofana","Kone","Yao","Diomande","Sangare","Gohi","Zaha","Koulibaly","Bakayoko","Ouattara","Diarra","Kra","Coulibaly"]),
    "England": (["Jack","Harry","Oliver","George","Charlie","Alfie","Thomas","William","James","Ethan","Noah","Finley","Archie","Mason","Leo","Samuel","Callum","Reece","Toby","Max"], ["Bennett","Clarke","Hughes","Walker","Turner","Cooper","Ward","Parker","Collins","Morgan","Bailey","Foster","Reed","Brooks","Hayes","Carter","Price","Russell","Griffiths","Ellis"]),
    "France": (["Lucas","Hugo","Theo","Enzo","Mathis","Nathan","Gabriel","Noah","Adam","Yanis","Ilyes","Kylian","Rayan","Malo","Léo","Antoine","Jules","Maxime","Evan","Sacha"], ["Moreau","Laurent","Lefevre","Roux","Fournier","Girard","Bonnet","Dupont","Lambert","Fontaine","Chevalier","Francois","Garnier","Faure","Andre","Mercier","Blanc","Guerin","Muller","Legrand"]),
    "Spain": (["Alejandro","Hugo","Pablo","Daniel","Alvaro","Adrian","Sergio","Mario","Diego","Javier","Iker","Marcos","Nico","Mateo","Ruben","Eric","Bruno","Gonzalo","Raul","Hector"], ["Garcia","Fernandez","Lopez","Martinez","Sanchez","Perez","Gomez","Martin","Jimenez","Ruiz","Hernandez","Diaz","Moreno","Alvarez","Romero","Navarro","Torres","Dominguez","Vazquez","Castro"]),
    "Germany": (["Lukas","Leon","Finn","Jonas","Noah","Paul","Felix","Maximilian","Ben","Elias","Tim","Moritz","Niklas","David","Anton","Julian","Mats","Florian","Timo","Emil"], ["Muller","Schmidt","Schneider","Fischer","Weber","Meyer","Wagner","Becker","Hoffmann","Schulz","Koch","Richter","Klein","Wolf","Neumann","Schwarz","Braun","Zimmermann","Kruger","Hartmann"]),
    "Italy": (["Lorenzo","Matteo","Leonardo","Andrea","Riccardo","Tommaso","Gabriele","Edoardo","Federico","Alessandro","Nicolo","Davide","Samuele","Pietro","Luca","Marco","Elia","Filippo","Michele","Antonio"], ["Rossi","Russo","Ferrari","Esposito","Bianchi","Romano","Colombo","Ricci","Marino","Greco","Bruno","Gallo","Conti","De Luca","Costa","Giordano","Mancini","Rizzo","Lombardi","Moretti"]),
    "Brazil": (["Joao","Lucas","Gabriel","Pedro","Matheus","Guilherme","Rafael","Bruno","Caio","Vinicius","Thiago","Enzo","Felipe","Arthur","Davi","Heitor","Murilo","Igor","Andre","Luan"], ["Silva","Santos","Oliveira","Souza","Costa","Pereira","Rodrigues","Almeida","Nascimento","Lima","Araujo","Fernandes","Carvalho","Gomes","Martins","Ribeiro","Barbosa","Rocha","Melo","Cardoso"]),
    "Argentina": (["Mateo","Santiago","Benjamin","Thiago","Tomas","Joaquin","Lautaro","Franco","Nicolas","Agustin","Facundo","Valentin","Luciano","Bruno","Juan","Enzo","Tiziano","Ramiro","Maximo","Dylan"], ["Gonzalez","Rodriguez","Gomez","Fernandez","Lopez","Diaz","Martinez","Perez","Sanchez","Romero","Alvarez","Torres","Ruiz","Acosta","Benitez","Medina","Herrera","Castro","Suarez","Molina"]),
    "United States": (["Liam","Noah","Mason","Ethan","Logan","Lucas","Jackson","Aiden","Carter","Grayson","Jayden","Caleb","Dylan","Owen","Wyatt","Elijah","Connor","Austin","Jordan","Miles"], ["Johnson","Williams","Brown","Jones","Miller","Davis","Wilson","Anderson","Taylor","Thomas","Moore","Martin","Jackson","Thompson","White","Harris","Clark","Lewis","Walker","Robinson"]),
    "Mexico": (["Santiago","Mateo","Sebastian","Leonardo","Matias","Diego","Emiliano","Gael","Daniel","Angel","Luis","Carlos","Javier","Miguel","Andres","Fernando","Rodrigo","Alexis","Eduardo","Rafael"], ["Hernandez","Garcia","Martinez","Lopez","Gonzalez","Perez","Rodriguez","Sanchez","Ramirez","Cruz","Flores","Gomez","Morales","Vazquez","Reyes","Jimenez","Torres","Diaz","Castillo","Ortega"]),
    "Japan": (["Haruto","Yuto","Sota","Ren","Yuki","Kaito","Riku","Takumi","Daiki","Ryota","Kenta","Shota","Itsuki","Hayato","Naoki","Keita","Toma","Akira","Hiroto","Minato"], ["Sato","Suzuki","Takahashi","Tanaka","Watanabe","Ito","Yamamoto","Nakamura","Kobayashi","Kato","Yoshida","Yamada","Sasaki","Yamaguchi","Matsumoto","Inoue","Kimura","Hayashi","Shimizu","Mori"]),
    "South Korea": (["Min-jun","Seo-jun","Do-yun","Ye-jun","Si-woo","Ji-ho","Ha-jun","Ju-won","Hyun-woo","Jun-ho","Ji-hoon","Seung-min","Tae-yang","Dong-hyun","Woo-jin","Joon","Min-ho","Sung-ho","Jae-hyun","Eun-woo"], ["Kim","Lee","Park","Choi","Jung","Kang","Cho","Yoon","Jang","Lim","Han","Shin","Seo","Kwon","Hwang","Ahn","Song","Jeon","Hong","Oh"]),
    "Australia": (["Jack","Oliver","Noah","William","Henry","Charlie","Leo","Thomas","Hudson","Lachlan","Cooper","Archie","Ethan","Max","Oscar","Luca","Harrison","Finn","Riley","Bailey"], ["Smith","Jones","Williams","Brown","Wilson","Taylor","Johnson","White","Martin","Anderson","Thompson","Walker","Harris","Ryan","Robinson","Kelly","King","Campbell","Mitchell","Ward"]),
    "Portugal": (["Joao","Francisco","Afonso","Martim","Rodrigo","Duarte","Goncalo","Tiago","Diogo","Rafael","Lucas","Miguel","Pedro","Bruno","Andre","Tomas","David","Nuno","Fabio","Rui"], ["Silva","Santos","Ferreira","Pereira","Oliveira","Costa","Rodrigues","Martins","Sousa","Fernandes","Goncalves","Gomes","Lopes","Marques","Alves","Almeida","Ribeiro","Carvalho","Teixeira","Moreira"]),
    "Netherlands": (["Daan","Sem","Milan","Levi","Luuk","Lucas","Finn","Jesse","Liam","Thijs","Mees","Bram","Noud","Timo","Sven","Ruben","Jayden","Jens","Mats","Lars"], ["De Jong","Jansen","De Vries","Van den Berg","Bakker","Visser","Smit","Meijer","De Boer","Mulder","De Groot","Bos","Vos","Peters","Hendriks","Van Dijk","Dekker","Brouwer","De Wit","Dijkstra"]),
}


def generate_player(*, seed: int | None = None) -> dict:
    rng = random.Random(seed)
    age = rng.randint(15, 23)
    ability = AbilityGenerator(rng).generate(age)
    true_potential = PotentialGenerator(rng).generate(age, ability)

    position_records = PositionGenerator(rng).generate()
    primary_position = position_records[0]["position"]
    nationality = rng.choice(list(NAME_POOLS))
    first_names, last_names = NAME_POOLS[nationality]

    result = {
        "first_name": rng.choice(first_names),
        "last_name": rng.choice(last_names),
        "age": age,
        "nationality": nationality,
        "preferred_foot": rng.choice(["Left", "Right", "Both"]),
        "current_ability": ability,
        "true_potential": true_potential,
        "position_records": position_records,
        "style_records": PlayingStyleGenerator(rng).generate(),
        "attribute_records": AttributeGenerator(rng).generate(
            ability,
            true_potential,
            age,
            primary_position=primary_position,
        ),
    }
    validate_generated_player(result)
    return result

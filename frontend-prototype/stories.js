/* Fictional editorial fixtures. Each report represents one distinct sample outlet. */
const outlets = {
  coast: ["Coast Ledger", "Tamil", "ta", "Left"],
  city: ["City Record", "English", "en", "Centre"],
  south: ["Southern Dispatch", "Telugu", "te", "Right"],
  lok: ["Lok Patrika", "Hindi", "hi", "Centre"],
  civic: ["Civic Review", "English", "en", "Left"],
  state: ["State Journal", "Marathi", "mr", "Right"],
  keral: ["Backwater Post", "Malayalam", "ml", "Left"],
  desa: ["Desa Vartha", "Kannada", "kn", "Centre"],
  lokam: ["Delta Chronicle", "Bengali", "bn", "Left"],
  purva: ["Purva Bulletin", "Assamese", "as", "Centre"],
  guj: ["Western Record", "Gujarati", "gu", "Right"]
};

const stories = [
  {
    id: "chennai", topic: "Infrastructure", region: "Tamil Nadu", place: "Chennai", time: "3h ago",
    image: "assets/chennai-metro.webp", alt: "Illustration of an elevated metro train passing over Chennai",
    title: "Chennai weighs a new metro link for its outer suburbs",
    summary: "A proposed rail corridor brings the promise of shorter commutes into a debate over station access and land use.",
    reports: [
      ["coast","சென்னையின் புறநகர் மெட்ரோ திட்டத்தில் நிலையங்களை எளிதில் அடைய முடியுமா?","Can commuters reach the stations in Chennai’s suburban metro plan?"],
      ["city","Chennai opens consultations on a suburban metro corridor"],
      ["south","కొత్త మెట్రో మార్గంపై భూసేకరణ ప్రశ్నలు","Land acquisition questions surround the proposed metro route"],
      ["lok","चेन्नई मेट्रो विस्तार पर यात्रियों से सुझाव मांगे गए","Chennai invites commuters to comment on metro expansion"],
      ["civic","Outer suburbs seek bus links alongside metro expansion"],
      ["state","चेन्नई मेट्रो विस्ताराच्या खर्चावर चर्चा","Debate over the cost of Chennai’s metro expansion"],
      ["desa","ಚೆನ್ನೈ ಮೆಟ್ರೊ ಯೋಜನೆ ಕುರಿತು ಸಾರ್ವಜನಿಕರ ಅಭಿಪ್ರಾಯ ಸಂಗ್ರಹ","Public feedback sought on Chennai metro plan"],
      ["lokam","চেন্নাইয়ের প্রান্তে মেট্রো সংযোগের দাবি","Outer Chennai residents seek a metro connection"]
    ]
  },
  {
    id: "kerala", topic: "Environment", region: "Kerala", place: "Kuttanad", time: "5h ago",
    image:"assets/kerala-wetland.webp", alt:"Illustration of Kerala’s green backwater landscape",
    title:"Kerala villages map the wetlands that keep floods at bay",
    summary:"Residents in Kuttanad are recording seasonal waterways to help decide which channels should be restored first.",
    reports:[
      ["keral","കുട്ടനാട്ടിലെ നീർത്തടങ്ങളുടെ ഭൂപടം തയ്യാറാക്കി നാട്ടുകാർ","Kuttanad residents map local wetlands"],
      ["civic","Village mapping project follows the paths of seasonal floods"],
      ["coast","வெள்ளத்தைத் தடுக்க நீர்வழிகளை வரைபடமாக்கும் கிராமங்கள்","Villages map waterways to reduce flood risk"],
      ["city","Kuttanad restoration survey begins with local water channels"]
    ]
  },
  {
    id:"solar",topic:"Energy",region:"Rajasthan",place:"Jodhpur",time:"6h ago",
    image:"assets/rajasthan-solar.webp",alt:"Illustration of solar panels across an arid landscape",
    title:"Rajasthan’s solar cooperatives look beyond the grid",
    summary:"A group of rural cooperatives is exploring shared storage to keep power available after sunset.",
    reports:[
      ["lok","राजस्थान में सौर सहकारी समितियाँ साझा बैटरी पर विचार कर रही हैं","Solar cooperatives in Rajasthan consider shared batteries"],
      ["guj","સૌર ઊર્જા સંગ્રહના ખર્ચ પર સહકારી મંડળીઓની ચર્ચા","Cooperatives debate the cost of solar storage"],
      ["state","सौर सहकारी संस्थांची सामायिक ऊर्जा साठवणुकीवर चर्चा","Solar cooperatives discuss shared energy storage"],
      ["south","సౌర విద్యుత్ నిల్వపై గ్రామీణ సంఘాల దృష్టి","Rural cooperatives focus on solar power storage"]
    ]
  },
  {
    id:"assam",topic:"Economy",region:"Assam",place:"Dibrugarh",time:"8h ago",
    image:"assets/assam-tea.webp",alt:"Illustration of rows of tea bushes in Assam",
    title:"Assam tea growers trial a shared route to market",
    summary:"Small growers are testing joint transport to cut the time between picking leaves and reaching the factory.",
    reports:[
      ["purva","অসমৰ ক্ষুদ্ৰ চাহ খেতিয়কে একেলগে পাত কঢ়িওৱাৰ পৰীক্ষা চলাইছে","Assam’s small tea growers trial joint leaf transport"],
      ["lokam","চা পাত কারখানায় পৌঁছতে যৌথ পরিবহনের উদ্যোগ","Growers try shared transport to bring tea leaves to factories"],
      ["city","Assam tea growers share transport in a local pilot"],
      ["guj","ચાના નાના ઉત્પાદકો માટે સહિયારા પરિવહનનો પ્રયોગ","Small tea producers test shared transport"]
    ]
  }
];

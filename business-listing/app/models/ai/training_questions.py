"""Questions we wrote to train the assistant: topic -> English, Nepali, and Nepali in English letters.
"Other" is everyday conversation: everything that is not about the figures. Run  python -m app.models.ai.train  after changing this file."""


def lines(text):
    return [line.strip() for line in text.strip().split("|") if line.strip()]


ENGLISH = {name: lines(text) for name, text in {
    "Profit": """what are my profits|how much money do I keep after costs|did the business make or lose money|what is my profit margin|how much did I earn
        |what is left after paying all the costs|did we finish the month with a gain or a loss|what do I actually keep|are we in profit|net income this month
        |show my earnings after expenses|how profitable are we|did we end in the black or in the red|the final figure after all costs|how much of the sales is really mine
        |what do I pocket at the end|am I making anything|how big is my gain|bottom line figure for the business|how much is left over for me|profit from esewa|profit on printers""",
    "Revenue": """how much did I sell for|what is my total revenue|how much money came in|how much money came from this payment method|how much did the website sell
        |total takings|how much have customers paid me in total|what were my sales in money|turnover this year|how much came from khalti|cash received from customers
        |sales total for last week|value of everything sold|how much did facebook bring|money collected by card|gross income|how much business did we do|how much was paid by qr|sales in november
        |how much from emails|how much from the shop|sales from email|money made through facebook|revenue from adverts|how much from cash|how much did emails bring in""",
    "Units": """how many units were sold|how many items did customers buy|number of products sold|how many pieces did we sell|quantity sold last week|how many printers did we sell
        |count of goods sold|how many laptops went to customers|how many things have been bought|sold quantity this month|number of routers sold|how many did we move|total pieces that left the shop""",
    "Cost": """what did I spend|where does my money go|what are my biggest expenses|how much did my goods and adverts cost|what is eating my money|where did all the money go
        |which costs are the largest|total spending|my outgoings this month|how much have I paid out|how much money went out|what am I paying for|expenses last week|how much did it cost to run|money spent so far|list my costs
        |how much did I spend on adverts|advertising costs|money spent on facebook ads""",
    "Payments": """how did customers pay|which payment method is used most|do customers use wallets or cash|split of sales by payment method|what is the favourite way to pay
        |most popular payment option|do people pay digitally|share of each wallet|how are people paying me|breakdown of payments|which wallet earns the most|common ways customers settle the bill""",
    "Channels": """where do my sales come from|how do customers find me|which channel brings the most orders|store sales against online sales|which place sells the most for me, the shop or the website
        |where do most orders come from|source of my sales|sales by channel|what brings customers in|where are buyers coming from|which part of the business sells the most|best place to sell|what is driving orders|how do orders reach us""",
    "Ads": """are my ads working|is advertising worth the money|which ad platform is best or worst|what is my return on ad spend|am I wasting money on ads|should I stop running ads on a platform
        |do my promotions bring sales|is tiktok paying off|how are my facebook campaigns doing|is the marketing money well used|results of my adverts|are google ads any good|did the promotion pay for itself|return on marketing|which campaign should I cut""",
    "Email": """what is my email delivery rate|are my emails reaching people|do people open my emails|how are my newsletters doing|do my messages get to the inbox
        |how many emails bounced|email open rate|did the last mail campaign go well|are my mails going to spam|how many people clicked the email|is anybody reading the newsletter|email performance""",
    "Reviews": """what do customers think of my store|are my customers happy|what is my store rating|any complaints from customers|what is my reputation|do people like us|how satisfied are buyers
        |latest customer feedback|how many stars do we have|what are people saying about the shop|is the service good according to customers|average rating|show me reviews|did anyone complain|how do shoppers feel about us""",
    "Stock": """how much stock is left|what is in my inventory|how many of these do I still have|what is in the warehouse|how many units remain|how many printers are left|current stock level|remaining laptops
        |goods in storage|how much is on the shelves|what do we have available|how many routers are in stock|inventory count|value of my stock|do we still have scanners""",
    "BestSellers": """which products sell the most|what is my best product|what do customers buy most|which product is most popular|what is trending in my shop|which item is flying off the shelves|my winning products
        |top selling items|top products|favourite products of customers|what is in demand|which product earns the most|highest selling goods|what sells fast|rank my best products""",
    "SlowSellers": """which products sell the least|what is not selling|which items are unpopular|slow moving products|which goods are failing|products nobody buys|what is gathering dust|worst performing items
        |least popular products|lowest selling goods|what is hard to sell|items at the bottom of the ranking|which products are doing badly|what do customers ignore|weakest products""",
    "Restock": """what should I restock|which products are about to run out|what do I need to order from the supplier|which stock should I increase|what is running low|what will be out of stock soon|which goods should I refill
        |what must I buy again|how much should I order|which items will finish soon|what needs to be reordered|what are we short of|which products need more stock|how many printers should I order|prepare my supplier order""",
    "Reduce": """which stock should I reduce|what should I stop ordering|which products do I have too many of|money stuck in stock that does not sell|is my cash locked in unsold goods|where did I overstock
        |what am I overstocked on|what should I buy less of|which goods are too many|excess inventory|which product should I order less|what stock should I clear|too much of what|spare stock|cut down stock of which item""",
    "Growth": """how is my business doing|give me a summary|is my business growing|am I doing better than before|overview of the company|is the company in good shape|how are things going|give me the big picture
        |how did we perform|sum everything up|business report|are we getting better|quick status of the shop|compare this month with last month|how was this month overall|are we improving compared with last month|how healthy is the business""",
    "Trend": """show me a chart of my sales|draw a graph of revenue over time|how have my sales changed over the months|plot my sales|sales history|show the sales line|graph of profit over time
        |show sales week by week|let me see the revenue graph|chart of esewa sales|visualise my sales|how did sales move over the year|draw my revenue|timeline of sales""",
    "Forecast": """what will I sell next month|predict my future sales|how will business be in the coming weeks|forecast my revenue|what can I expect next week|estimate the sales for next month
        |how much will I make in the future|what is coming in sales|expected sales|projection for the next quarter|what does the future look like|will sales go up next month|guess next week's sales""",
    "Why": """why did my profit change|what caused my sales to drop|what is the reason sales went up|explain the change in my earnings|why are we earning less|what made profit fall|why is this month better
        |what is behind the rise|what changed since last month|reason for the loss|why did sales go down|what pulled profit down|what went wrong|explain the difference from last month""",
    "Advice": """how can I make more profit|what should I do next|give me advice to improve my business|how do I grow my income|how can the business improve|tips for my shop|what would you do if you were me|ideas to earn more
        |suggest something|what should I focus on|how do I sell more|recommend the next step|help me increase sales|what is the best move now|how do I fix my business""",
    "ProductProfit": """which products are losing money|how much loss did we make from ads on specific products|profit for each product|which items made a loss|are any products losing money on ads
        |profit per product after adverts|show me the loss by product|which product did the ads lose money on|did any item cost more than it earned|break the profit down by product|which goods are not profitable
        |ad losses on each item|which products are not worth advertising|profit by product this month|what products am I making a loss on|loss on individual products from facebook ads""",
    "Other": """what is the weather today|who won the match|tell me a joke|how do I cook rice|what is the capital of japan|write a poem|sing a song|what time is it|who are you|translate this to hindi|how far is the moon
        |who is the president|best movie to watch|how do I lose weight|what is the meaning of life|write python code|how old is the universe|recommend a book|how do I get to the airport|solve this maths problem
        |play music|open youtube|how do I tie a tie|what is my name|book a flight|news today|how to make tea|define photosynthesis|tell me a story|what is two plus two|yo what is up|how are you|how is it going|how was your day|good morning|good night|I am bored|I am tired today|I feel sad|you are funny
        |what can you do|are you a robot|who made you|do you like football|nice to meet you|let us just talk|can we chat|tell me something interesting|what should I eat for dinner|I had a long day|that is great|ok cool|haha|I love you
        |write a birthday message for my mother|give me a name for my dog|how do I stay motivated|what do you think about nepal|tell me about mount everest|help me write a message to my friend|what is artificial intelligence
        |how do I learn to code|explain gravity|what is your favourite colour|where should I go on holiday|write a caption for my photo|how do I talk to a difficult employee|what does entrepreneur mean|what should I do about a rude customer|how do I calm down an angry customer|how should I ask my boss for leave|what should I say in an interview
        |my friend is angry with me what should I do|how do I hire good staff|give me tips for public speaking|I am stressed about money|I am worried about the future|money makes me anxious|I had a fight with a customer today|suggest a movie|recommend a good book""",
}.items()}

NEPALI = {name: lines(text) for name, text in {
    "Profit": """मेरो नाफा कति भयो|यो महिना कति नाफा भयो|मैले कति कमाएँ|खर्च कटाएर कति बच्यो|मलाई घाटा भयो कि नाफा|मेरो कमाई कति छ|नाफा कति प्रतिशत छ|व्यापारमा कति फाइदा भयो|इसेवाबाट कति नाफा भयो
        |सबै खर्च पछि मेरो हातमा कति पर्‍यो|यो वर्षको नाफा बताउनुहोस्|के म नाफामा छु
        |खर्च काटेर कति बच्छ|लागत घटाउँदा कति फाइदा रह्यो|सबै कटाएर हातमा कति बाँकी रह्यो|कति पैसा बचत भयो|म घाटामा छु कि""",
    "Revenue": """कति बिक्री भयो|कुल आम्दानी कति भयो|इसेवाबाट कति पैसा आयो|खल्तीबाट कति आयो|नगद कति आयो|वेबसाइटबाट कति बिक्री भयो|गत महिना कति रुपैयाँको बिक्री भयो|जम्मा कति पैसा उठ्यो
        |ग्राहकले कति पैसा तिरे|इमेलबाट कति आम्दानी भयो|पसलबाट कति रकम आयो|फोनपेबाट कति पैसा आयो|यो हप्ताको बिक्री कति हो
        |आज कति पैसा उठ्यो|कार्डबाट कति रकम आयो|अनलाइनबाट कति कारोबार भयो|कति रुपैयाँ आयो""",
    "Units": """कति वटा सामान बिक्यो|कति थान बिक्यो|कति वटा प्रिन्टर बिक्यो|यो महिना कति वटा बेचियो|ल्यापटप कति वटा बिक्यो|जम्मा कति वटा सामान बेचें|राउटर कति थान बेचियो|बिक्री भएको सामानको संख्या कति हो
        |कति ओटा सामान गयो|फोन कति वटा बेचें""",
    "Cost": """मेरो खर्च कति भयो|पैसा कहाँ खर्च भयो|सबैभन्दा धेरै खर्च केमा भयो|यो महिना कति खर्च गरें|लागत कति लाग्यो|मेरो पैसा कहाँ गइरहेको छ|जम्मा कति पैसा बाहिर गयो|सामान किन्न कति खर्च भयो
        |के के मा पैसा गयो|कति रकम खर्चिएँ
        |विज्ञापनमा कति खर्च भयो|विज्ञापनमा कति पैसा लाग्यो|फेसबुकमा कति खर्च गरें""",
    "Payments": """ग्राहकले कसरी पैसा तिरे|कुन भुक्तानी माध्यम धेरै चल्छ|भुक्तानी कसरी भयो|मानिसहरू नगद तिर्छन् कि डिजिटल|सबैभन्दा धेरै प्रयोग हुने भुक्तानी तरिका कुन हो|भुक्तानीको विवरण देखाउनुहोस्|ग्राहकले कुन वालेट चलाउँछन्|पैसा तिर्ने माध्यम कुन कुन हुन्""",
    "Channels": """बिक्री कहाँबाट आउँछ|ग्राहक कहाँबाट आउँछन्|कुन ठाउँबाट धेरै बिक्री हुन्छ|अनलाइन धेरै बिक्छ कि पसलमा|धेरै अर्डर कहाँबाट आउँछ|बिक्रीको स्रोत के हो|ग्राहकले हामीलाई कसरी भेट्छन्|कुन माध्यमबाट धेरै सामान बिक्छ
        |धेरै ग्राहक कुन ठाउँबाट आउँछन्|अर्डर कताबाट आइरहेको छ|कहाँबाट बढी किन्छन्""",
    "Ads": """मेरो विज्ञापनले काम गरिरहेको छ|विज्ञापनमा पैसा खेर गयो कि|फेसबुक विज्ञापन राम्रो छ|कुन विज्ञापन सबैभन्दा राम्रो छ|विज्ञापनबाट कति फाइदा भयो|टिकटक विज्ञापन बन्द गरौं कि|विज्ञापनको नतिजा कस्तो छ|मार्केटिङमा लगाएको पैसा उठ्यो|गुगल विज्ञापन कस्तो चल्दैछ
        |विज्ञापन गर्नु ठीक छ|प्रचारमा लगाएको पैसा फर्कियो""",
    "Email": """मेरो इमेल पुगिरहेको छ|कति इमेल पुग्यो|मानिसले इमेल खोल्छन्|इमेल अभियान कस्तो भयो|कति जनाले इमेल पढे|इमेल पुग्ने दर कति छ|मेरो इमेल स्प्याममा जान्छ कि|इमेलको नतिजा देखाउनुहोस्""",
    "Reviews": """ग्राहक खुसी छन्|ग्राहकले मेरो पसलबारे के भन्छन्|मेरो पसलको रेटिङ कति छ|कुनै गुनासो आएको छ|ग्राहकको प्रतिक्रिया कस्तो छ|मानिसहरूलाई हाम्रो सेवा मन पर्छ|समीक्षा देखाउनुहोस्|कति तारा पाएका छौं""",
    "Stock": """कति सामान बाँकी छ|गोदाममा के के छ|स्टकमा कति छ|कति वटा प्रिन्टर बाँकी छ|मौज्दात कति छ|ल्यापटप कति वटा बाँकी छन्|पसलमा अहिले कति सामान छ|स्टक देखाउनुहोस्|राउटर अझै बाँकी छ
        |अब कति थान बाँकी रह्यो|स्क्यानर कति वटा छन्""",
    "BestSellers": """कुन सामान धेरै बिक्यो|सबैभन्दा धेरै के बिक्छ|सबैभन्दा राम्रो सामान कुन हो|ग्राहकले के धेरै किन्छन्|कुन सामानको माग धेरै छ|कुन सामान छिटो बिक्छ|धेरै बिक्ने सामान देखाउनुहोस्|सबैभन्दा लोकप्रिय सामान कुन हो|कुन सामानले धेरै नाफा दिन्छ
        |सबैभन्दा चलेको सामान कुन हो|के बढी चल्छ""",
    "SlowSellers": """कुन सामान कम बिक्यो|सबैभन्दा कम के बिक्छ|कुन सामान बिक्दैन|कुन सामान बिकेको छैन|कसैले नकिन्ने सामान कुन हो|कुन सामान ढिलो बिक्छ|कम माग भएको सामान कुन हो|कमजोर सामान कुन कुन हुन्
        |कुन सामान चलेन|ग्राहकले के किन्दैनन्""",
    "Restock": """मैले कुन सामान थप्नुपर्छ|कुन सामान सकिन लाग्यो|के अर्डर गर्नुपर्छ|कुन सामान मगाउनुपर्छ|कति सामान अर्डर गरौं|कुन स्टक बढाउनुपर्छ|कुन सामान चाँडै सकिन्छ|अब के के किन्नुपर्छ|सप्लायरबाट के मगाऊँ|स्टक कम भएको सामान कुन हो
        |कति वटा मगाउनु ठीक हुन्छ|नयाँ सामान के के मगाउने|कुन सामान घट्दै गएको छ|के के सकिँदै छ""",
    "Reduce": """कुन सामान घटाउनुपर्छ|कुन सामान धेरै भयो|कुन सामान मगाउन बन्द गरौं|स्टक कुन घटाउने|चाहिनेभन्दा बढी सामान कुन छ|पैसा कुन सामानमा अड्किएको छ|कुन सामान कम अर्डर गर्ने|बढी भएको स्टक कुन हो
        |आवश्यकताभन्दा बढी के किनेको छु|कुन सामान थुप्रिएको छ""",
    "Growth": """मेरो व्यापार कस्तो छ|व्यापार कस्तो चलिरहेको छ|सारांश दिनुहोस्|मेरो व्यापार बढिरहेको छ|पहिलेभन्दा राम्रो भइरहेको छ|समग्र अवस्था कस्तो छ|यो महिना कस्तो रह्यो|कम्पनीको हालत कस्तो छ|गत महिनासँग तुलना गर्नुहोस्
        |हाम्रो पसलको अवस्था कस्तो छ|कारोबार ठीक छ""",
    "Trend": """बिक्रीको चार्ट देखाउनुहोस्|बिक्रीको ग्राफ देखाऊ|समयसँगै बिक्री कसरी बदलियो|आम्दानीको ग्राफ बनाउनुहोस्|बिक्रीको इतिहास देखाउनुहोस्|हरेक हप्ताको बिक्री ग्राफमा देखाउनुहोस्|नाफाको चार्ट हेर्न चाहन्छु""",
    "Forecast": """अर्को महिना कति बिक्री होला|आउने हप्ता कति बिक्री हुन्छ|भविष्यमा बिक्री कस्तो होला|आगामी महिनाको अनुमान कति छ|बिक्रीको भविष्यवाणी गर्नुहोस्|अर्को हप्ता कति आम्दानी होला|आउने दिनमा व्यापार कस्तो हुन्छ|बिक्री बढ्छ कि घट्छ
        |आउँदो महिना कति कमाउँछु|भोलिका दिनमा कति बिक्ला""",
    "Why": """नाफा किन घट्यो|बिक्री किन बढ्यो|किन कम कमाइ भयो|नाफा घट्नुको कारण के हो|यस्तो किन भयो|बिक्री घट्नुको कारण बताउनुहोस्|के कारणले नाफा बढ्यो|यो महिना किन कम भयो
        |कम बिक्री हुनुको कारण के हो|आम्दानी किन घटेको""",
    "Advice": """नाफा कसरी बढाउने|मैले अब के गर्नुपर्छ|सल्लाह दिनुहोस्|व्यापार कसरी सुधार्ने|धेरै पैसा कसरी कमाउने|बिक्री कसरी बढाउने|मलाई सुझाव दिनुहोस्|अबको राम्रो कदम के हो
        |आम्दानी बढाउन के गर्ने|व्यापार बढाउन के गर्नुपर्छ|पसल राम्रो बनाउन के गरूँ""",
    "ProductProfit": """कुन सामानमा घाटा भयो|कुन कुन सामानले घाटा दियो|हरेक सामानको नाफा कति छ|विज्ञापनबाट कुन सामानमा घाटा भयो|सामान अनुसार नाफा देखाऊ|कुनै सामानमा घाटा छ कि|कुन सामान बेचेर घाटा लाग्यो
        |विज्ञापन गरेको कुन सामानले नाफा दिएन|प्रत्येक सामानको नाफा नोक्सान|सामान अनुसार घाटा कति|कुन वस्तुमा नोक्सान भयो|फेसबुक विज्ञापनले कुन सामानमा घाटा गरायो""",
    "Other": """आज मौसम कस्तो छ|नेपालको राजधानी कहाँ हो|एउटा गीत गाऊ|मलाई कथा सुनाऊ|भात कसरी पकाउने|कति बज्यो|तिम्रो नाम के हो|आज कुन दिन हो|फुटबल कसले जित्यो|प्रधानमन्त्री को हो|काठमाडौं कसरी जाने|चुट्किला सुनाऊ
        |सगरमाथा कति अग्लो छ|राम्रो फिल्म कुन हो|टाउको दुख्यो के गरौं|चिया कसरी बनाउने|आज समाचार के छ|मेरो साथी कहाँ छ
        |घाम लाग्छ|हिउँ पर्ने हो|बाहिर जाडो छ|नेपालमा कति प्रदेश छन्|संसारमा कति देश छन्|नेपालको जनसंख्या कति हो|सबैभन्दा लामो नदी कुन हो|सबैभन्दा ठूलो देश कुन हो|मलाई अंग्रेजी सिकाऊ|दुई र दुई कति हुन्छ|मेरो उमेर कति हो|तिमी को हौ|बस कति बजे आउँछ|दसैं कहिले हो|राम्रो होटल कहाँ छ|मोबाइल कसरी बनाउने|कुकुरले किन भुक्छ|गाडी कसरी चलाउने|आज छुट्टी छ|बिरामी भएँ के खाऊँ
        |मौसम कस्तो छ|भोलिको मौसम कस्तो हुन्छ|पानी पर्दैछ|के छ खबर|सन्चै हुनुहुन्छ|तपाईंलाई कस्तो छ|शुभ प्रभात|शुभ रात्री|मलाई अल्छी लाग्यो|आज धेरै थाकें|केही रमाइलो कुरा गरौं|तिमीलाई कसले बनायो|तिमी के के गर्न सक्छौ
        |बेलुका के खाऊँ|मलाई केही राम्रो कुरा भन|साथीलाई जन्मदिनको सन्देश लेखिदेऊ|नेपालको बारेमा केही भन|सगरमाथाको बारेमा भन|कुरा गरौं न|ल ठीक छ|कस्तो रमाइलो""",
}.items()}

ROMAN = {name: lines(text) for name, text in {
    "Profit": "mero nafa kati bhayo|yo mahina kati nafa bhayo|maile kati kamaye|kharcha katayera kati bachyo|ghata bhayo ki nafa|mero kamai kati cha|kati faida bhayo",
    "Revenue": "kati bikri bhayo|esewa bata kati paisa aayo|khalti bata kati aayo|jamma kati amdani bhayo|nagad kati aayo|website bata kati bikri bhayo|gata mahina ko bikri kati ho",
    "Units": "kati wota saman bikyo|kati wota printer bikyo|kati than bechiyo|laptop kati wota bikyo|jamma kati ota bechiyo",
    "Cost": "mero kharcha kati bhayo|paisa kaha kharcha bhayo|sabai bhanda dherai kharcha kema bhayo|kati kharcha gare|lagat kati lagyo",
    "Payments": "grahak le kasari paisa tire|kun payment dherai chalcha|bhuktani kasari bhayo|nagad ki digital dherai tirchan|kun wallet dherai chalcha",
    "Channels": "bikri kaha bata aaucha|grahak kaha bata aauchan|online dherai bikcha ki pasal ma|kun thau bata dherai bikri huncha",
    "Ads": "mero bigyapan le kaam gariraheko cha|facebook ads ramro cha|kun bigyapan ramro cha|ads ma paisa khera gayo|bigyapan bata kati faida bhayo",
    "Email": "mero email pugiraheko cha|kati email pugyo|manche le email kholchan|email kasto bhayo",
    "Reviews": "grahak khusi chan|grahak le ke bhanchan|mero pasal ko rating kati cha|kunai gunaso aayo",
    "Stock": "kati saman baki cha|stock ma kati cha|godam ma ke ke cha|printer kati wota baki cha|laptop baki cha",
    "BestSellers": "kun saman dherai bikyo|sabai bhanda dherai ke bikcha|sabai bhanda ramro saman kun ho|kun saman ko maag dherai cha",
    "SlowSellers": "kun saman kam bikyo|sabai bhanda kam ke bikcha|kun saman bikdaina|kun saman bikeko chaina",
    "Restock": "kun saman thapnu parcha|kun saman sakina lagyo|ke order garnu parcha|kun saman magaunu parcha|kun stock badhaunu parcha",
    "Reduce": "kun saman ghataunu parcha|kun saman dherai bhayo stock ma|kun saman magauna banda garau|badhi stock kun ho",
    "Growth": "mero byapar kasto cha|byapar kasto chaliraheko cha|saransha dinus|mero byapar badhiraheko cha|yo mahina kasto rahyo",
    "Trend": "bikri ko chart dekhau|bikri ko graph dekhaunus|bikri ko itihas dekhau",
    "Forecast": "arko mahina kati bikri hola|aaune hapta kati bikri huncha|bhavishya ma bikri kasto hola|arko mahina ko anuman",
    "Why": "nafa kina ghatyo|bikri kina badhyo|kina kam bhayo|nafa ghatnu ko karan ke ho",
    "Advice": "nafa kasari badhaune|aba ke garnu parcha|sallah dinus|byapar kasari sudharne|bikri kasari badhaune|sujhab dinus",
    "ProductProfit": "kun saman ma ghata bhayo|kun saman le ghata diyo|saman anusar nafa dekhau|bigyapan bata kun saman ma ghata bhayo",
    "Other": "k cha khabar|sanchai hunuhuncha|timi lai kasle banayo|malai alchi lagyo|aaja mausam kasto cha|euta geet gau|malai katha sunau|kati bajyo|timro naam ke ho|bhat kasari pakaune|football kasle jityo|momo kasari banaune",
}.items()}

async function getSerie() {
    const url = await fetch("./data/series_vidzy.json")
    const resp = await url.json()
    const allSerie  = resp.series
    getName(allSerie)
    
}
getSerie()

function getName(data) {
    const allSerie = data.series
    const title = data.filter((s) => {
        return s.allSerie.title[0]
    })
     console.log(title); 
}

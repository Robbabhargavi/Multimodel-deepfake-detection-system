function previewFile(event){

let file = event.target.files[0]

let preview = document.getElementById("preview")

preview.innerHTML = ""

if(file.type.startsWith("image")){

let img = document.createElement("img")
img.src = URL.createObjectURL(file)
img.width = 250

preview.appendChild(img)

}

else if(file.type.startsWith("video")){

let v = document.createElement("video")
v.src = URL.createObjectURL(file)
v.width = 250
v.controls = true

preview.appendChild(v)

}

else if(file.type.startsWith("audio")){

let a = document.createElement("audio")
a.src = URL.createObjectURL(file)
a.controls = true

preview.appendChild(a)

}

}
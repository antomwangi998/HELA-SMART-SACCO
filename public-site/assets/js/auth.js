(() => {
  const API=(window.HELA_API_BASE_URL||"").replace(/\/+$/,"");
  const $=id=>document.getElementById(id);
  const loginForm=$("login-form"),registerForm=$("register-form");
  const error=$("auth-error"),success=$("auth-success");
  function message(el,text){error.style.display="none";success.style.display="none";el.textContent=text;el.style.display="block";}
  function setBusy(button,busy,label){button.disabled=busy;button.textContent=busy?"Please wait…":label;}
  async function request(path,options={}){
    const response=await fetch(API+path,{...options,headers:{"Content-Type":"application/json",...(options.headers||{})}});
    const data=await response.json().catch(()=>({}));
    if(!response.ok)throw new Error(data.detail||data.message||"Unable to complete request.");
    return data;
  }
  function selectTab(tab){
    const login=tab==="login";
    $("tab-login").classList.toggle("active",login);$("tab-register").classList.toggle("active",!login);
    loginForm.hidden=!login;registerForm.hidden=login;
    $("form-title").textContent=login?"Welcome back.":"Become a HELA member.";
    $("form-sub").textContent=login?"Sign in to continue to your account.":"Create your member profile to get started.";
    error.style.display="none";success.style.display="none";
  }
  $("tab-login").addEventListener("click",()=>selectTab("login"));
  $("tab-register").addEventListener("click",()=>selectTab("register"));
  loginForm.addEventListener("submit",async event=>{
    event.preventDefault();error.style.display="none";
    const button=$("login-submit");setBusy(button,true,"Sign in securely →");
    try{
      const identifier=$("login-phone").value.trim();
      const digits=identifier.replace(/\\D/g,"");
      const isPhone=/^[+\\d\\s()-]+$/.test(identifier)&&digits.length>=9;
      const credentials=isPhone?{phone:identifier,password:$("login-password").value}:{username:identifier,password:$("login-password").value};
      const result=await request("/api/auth/login",{method:"POST",body:JSON.stringify(credentials)});
      const token=result.access_token||result.token;
      if(!token)throw new Error("The API response did not contain an access token. Check that the API URL points to the HELA backend.");
      localStorage.setItem("ht",token);
      if(result.user?.must_change_password){
        message(success,"Your account requires a password update. Continue to the secure password-change screen.");
        localStorage.setItem("hela_force_password_change","1");
        window.location.href="portal.html";return;
      }
      const me=await request("/api/me",{headers:{Authorization:"Bearer "+token}});
      localStorage.setItem("hm",JSON.stringify(me));
      window.location.href="portal.html";
    }catch(err){message(error,err.message);}
    finally{setBusy(button,false,"Sign in securely →");}
  });
  registerForm.addEventListener("submit",async event=>{
    event.preventDefault();error.style.display="none";success.style.display="none";
    const password=$("register-password").value;
    if(password.length<12){message(error,"Your password must contain at least 12 characters.");return;}
    if(password!==$("confirm-password").value){message(error,"The passwords do not match.");return;}
    const button=$("register-submit");setBusy(button,true,"Create member account →");
    try{
      const result=await request("/api/auth/register",{method:"POST",body:JSON.stringify({
        first_name:$("first-name").value.trim(),last_name:$("last-name").value.trim(),
        phone:$("register-phone").value.trim(),id_number:$("national-id").value.trim(),
        email:$("register-email").value.trim()||null,password
      })});
      const token=result.access_token||result.token;
      if(!token)throw new Error(result.message||"The API response did not contain an access token.");
      localStorage.setItem("ht",token);
      const me=await request("/api/me",{headers:{Authorization:"Bearer "+token}});
      localStorage.setItem("hm",JSON.stringify(me));
      message(success,"Your member profile has been created. Redirecting to your portal…");
      setTimeout(()=>window.location.href="portal.html",900);
    }catch(err){message(error,err.message);}
    finally{setBusy(button,false,"Create member account →");}
  });
  if(localStorage.getItem("ht")&&localStorage.getItem("hm"))window.location.replace("portal.html");
})();
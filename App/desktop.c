#define UNICODE
#define _UNICODE
#define COBJMACROS
#include <windows.h>
#include <shobjidl.h>
#include <WebView2.h>
#include <stdio.h>
#define TITLE L"Fozzys Media Organizer 3.2 Beta"
static HWND window;
static ICoreWebView2Controller *ctrl;
static ICoreWebView2 *view;
static LPCWSTR address;
static BOOL (WINAPI *busy)(void);
static LONG picking;
__declspec(dllexport) BOOL WINAPI CloseForUpdate(void){
 return window && !picking && PostMessageW(window,WM_CLOSE,0,0);
}
static int error(LPCWSTR msg){MessageBoxW(window,msg,TITLE,MB_ICONERROR);return 1;}
static HRESULT failed(HRESULT hr){
 wchar_t t[400];swprintf(t,400,L"Fenster konnte nicht gestartet werden (0x%08lX). Bitte Microsoft Edge WebView2 Runtime und Schreibrechte im Programmordner pr\u00fcfen.",hr);
 error(t);DestroyWindow(window);return S_OK;
}
static void resize(void){
 RECT r;GetClientRect(window,&r);if(ctrl) ICoreWebView2Controller_put_Bounds(ctrl,r);
}
static LRESULT CALLBACK proc(HWND w,UINT m,WPARAM a,LPARAM b){
 switch(m){
 case WM_SIZE:if(ctrl && a!=SIZE_MINIMIZED)resize();break;
 case WM_MOVE:if(ctrl)ICoreWebView2Controller_NotifyParentWindowPositionChanged(ctrl);break;
 case WM_SETFOCUS:if(ctrl)ICoreWebView2Controller_MoveFocus(ctrl,COREWEBVIEW2_MOVE_FOCUS_REASON_PROGRAMMATIC);break;
 case WM_CLOSE:
 if(picking || busy()){MessageBoxW(w,L"Bitte den laufenden Vorgang abschlie\u00dfen oder in der App stoppen. Danach das Fenster schlie\u00dfen.",TITLE,MB_ICONINFORMATION);return 0;}
 DestroyWindow(w);return 0;
 case WM_DESTROY: PostQuitMessage(0);return 0;
 }
 return DefWindowProcW(w,m,a,b);
}
#define EH ICoreWebView2CreateCoreWebView2EnvironmentCompletedHandler
#define CH ICoreWebView2CreateCoreWebView2ControllerCompletedHandler
#define CALLBACKS(T,n,iid) static HRESULT WINAPI n##query(T* s,REFIID id,void**out){if(!out)return E_POINTER; *out=NULL;if(!IsEqualIID(id,&IID_IUnknown)&&!IsEqualIID(id,&iid))return E_NOINTERFACE;*out=s;return S_OK;} static ULONG WINAPI n##ref(T*s){return 2;} static ULONG WINAPI n##rel(T*s){return 1;}
CALLBACKS(CH,c,IID_ICoreWebView2CreateCoreWebView2ControllerCompletedHandler)
CALLBACKS(EH,e,IID_ICoreWebView2CreateCoreWebView2EnvironmentCompletedHandler)
static HRESULT WINAPI ready(CH*s,HRESULT hr,ICoreWebView2Controller*c){
 if(FAILED(hr)||!c)return failed(hr);
 ctrl=c;ICoreWebView2Controller_AddRef(ctrl);
 hr=ICoreWebView2Controller_get_CoreWebView2(ctrl,&view);
 if(FAILED(hr)||!view)return failed(hr);
 ICoreWebView2Settings *opt=NULL;
 if(SUCCEEDED(ICoreWebView2_get_Settings(view,&opt))){
 ICoreWebView2Settings_put_AreDevToolsEnabled(opt,FALSE);
 ICoreWebView2Settings_put_AreDefaultContextMenusEnabled(opt,FALSE);
 ICoreWebView2Settings_put_IsStatusBarEnabled(opt,FALSE);
 ICoreWebView2Settings_Release(opt);}
 resize();ICoreWebView2Controller_put_IsVisible(ctrl,TRUE);
 hr=ICoreWebView2_Navigate(view,address);
 return FAILED(hr)?failed(hr):S_OK;
}
static ICoreWebView2CreateCoreWebView2ControllerCompletedHandlerVtbl cv={cquery,cref,crel,ready};
static CH ch={&cv};
static HRESULT WINAPI created(EH*s,HRESULT hr,ICoreWebView2Environment*e){
 if(FAILED(hr)||!e)return failed(hr);
 hr=ICoreWebView2Environment_CreateCoreWebView2Controller(e,window,&ch);
 return FAILED(hr)?failed(hr):S_OK;
}
static ICoreWebView2CreateCoreWebView2EnvironmentCompletedHandlerVtbl ev={equery,eref,erel,created};
static EH eh={&ev};
__declspec(dllexport) void WINAPI ChooseFolder(wchar_t *buf,int size){
 if(InterlockedExchange(&picking,1))return;
 if(SUCCEEDED(CoInitializeEx(NULL,COINIT_APARTMENTTHREADED))){
 IFileOpenDialog *d=NULL;
 if(SUCCEEDED(CoCreateInstance(&CLSID_FileOpenDialog,NULL,CLSCTX_INPROC_SERVER,&IID_IFileOpenDialog,(void**)&d))){
 IFileOpenDialog_SetOptions(d,FOS_PICKFOLDERS|FOS_FORCEFILESYSTEM|FOS_PATHMUSTEXIST|FOS_DONTADDTORECENT);
 IShellItem *item=NULL; LPWSTR path=NULL;
 if(SUCCEEDED(IFileOpenDialog_Show(d,window))&&SUCCEEDED(IFileOpenDialog_GetResult(d,&item))){
 if(SUCCEEDED(IShellItem_GetDisplayName(item,SIGDN_FILESYSPATH,&path))){lstrcpynW(buf,path,size);CoTaskMemFree(path);}
 IShellItem_Release(item);}
 IFileOpenDialog_Release(d);}
 CoUninitialize();}
 InterlockedExchange(&picking,0);
}
__declspec(dllexport) int WINAPI ShowAlbum(LPCWSTR url,LPCWSTR profile,LPCWSTR loader,BOOL(WINAPI *check)(void)){
 busy=check;address=url;
 if(FAILED(CoInitializeEx(NULL,COINIT_APARTMENTTHREADED)))return error(L"COM konnte nicht gestartet werden.");
 HMODULE dll=LoadLibraryW(loader);
 HRESULT (WINAPI *create)(LPCWSTR,LPCWSTR,ICoreWebView2EnvironmentOptions*,EH*)=(void*)GetProcAddress(dll,"CreateCoreWebView2EnvironmentWithOptions");
 if(!create)return error(L"WebView2Loader.dll fehlt. Bitte das gesamte ZIP entpacken.");
 WNDCLASSW wc={0};wc.lpfnWndProc=proc;wc.hInstance=GetModuleHandleW(NULL);wc.lpszClassName=L"FozzysMediaOrganizer";wc.hIcon=LoadIconW(wc.hInstance,MAKEINTRESOURCEW(1));wc.hCursor=LoadCursorW(NULL,IDC_ARROW);wc.hbrBackground=(HBRUSH)GetStockObject(BLACK_BRUSH);
 RegisterClassW(&wc);
 window=CreateWindowW(wc.lpszClassName,TITLE,WS_OVERLAPPEDWINDOW,CW_USEDEFAULT,CW_USEDEFAULT,1280,840,NULL,NULL,wc.hInstance,NULL);
 if(!window)return error(L"Fenster konnte nicht erstellt werden.");
 ShowWindow(window,SW_SHOWMAXIMIZED);
 HRESULT hr=create(NULL,profile,NULL,&eh);if(FAILED(hr))failed(hr);
 MSG msg;while(GetMessageW(&msg,NULL,0,0)>0){TranslateMessage(&msg);DispatchMessageW(&msg);}
 if(view)ICoreWebView2_Release(view);
 if(ctrl){ICoreWebView2Controller_Close(ctrl);ICoreWebView2Controller_Release(ctrl);}
 CoUninitialize();return 0;
}
int WINAPI WinMain(HINSTANCE inst,HINSTANCE prev,LPSTR args,int show){
 SetProcessDPIAware();
 wchar_t root[1024],dir[1100],dll[1200],exe[1200],script[1200];
 DWORD n=GetModuleFileNameW(NULL,root,1024);if(!n||n>=1000)return error(L"Pfad zu lang.");
 *wcsrchr(root,L'\\')=0;
 swprintf(dir,1100,L"%ls\\App\\win",root);SetDllDirectoryW(dir);
 swprintf(dll,1200,L"%ls\\python312.dll",dir);
 swprintf(exe,1200,L"%ls\\pythonw.exe",dir);
 swprintf(script,1200,L"%ls\\App\\desktop.py",root);
 HMODULE py=LoadLibraryW(dll);
 int (*mainpy)(int,wchar_t**)=(void*)GetProcAddress(py,"Py_Main");
 if(!mainpy||GetFileAttributesW(script)==INVALID_FILE_ATTRIBUTES)return error(L"App fehlt. Bitte das ZIP vollst\u00e4ndig entpacken.");
 wchar_t* av[]={exe,L"-B",L"-X",L"utf8",script,NULL};
 int r=mainpy(5,av);if(r)error(L"Start fehlgeschlagen. Bitte ZIP und Schreibrechte pr\u00fcfen.");return r;
}

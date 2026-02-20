"""
client.py
---------
Encapsulates client side utilities to interact with RADAR.
"""
import glob
import logging
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Any
import requests
from requests import Response
from requests_toolbelt.multipart.encoder import MultipartEncoder
###############################################################################
## Credential Utils
class Credentials:
    """Deals with RADAR credentials"""

    clientId: str
    clientSecret: str
    redirectUrl: str
    userName: str
    userPassword: str

    def __init__(self, secret: str = "utils/.secret") -> None:
        cred: Dict[str, str] = {}
        with open(file=secret, mode="r") as sf:
            while line := sf.readline():
                key, value = line.split("=")
                cred[key] = value.rstrip('\n')
        self.clientId = cred["CLIENTID"]
        self.clientSecret = cred["CLIENTSECRET"]
        self.redirectUrl = cred["REDIRECTURL"]
        self.userName = cred["USERNAME"]
        self.userPassword = cred["USERPASSWORD"]

    def __call__(self, *args, **kwargs) -> Dict[str, str]:
        return self.__dict__
###############################################################################

###############################################################################    
## RADAR Test System utilities
class RADARClient:
    """
    Handles interactions with RADAR.
    """
    _base_endpoint: str
    _upload_endpoint: str
    _access_token: str
    _refresh_token: str
    _credentials: Dict[str, str]
    _general_timeout: int = 3600

    def __init__(self, uri: str, logger: logging.Logger) -> None:
        """
        Instantiates client with api endpoint, fetches the credentials
        and updates internal state.
        """
        self._base_endpoint = uri + "/radar/api/"
        self._upload_endpoint = uri + "/radar-ingest/upload/" 
        self._credentials = Credentials()()
        self.handle_auth(logger=logger)

    def handle_auth(self, logger: logging.Logger) -> None:
        """
        Handles oAuth2.0 authorization for RADAR. This method must be called
        to fetch the initial access_token and refresh_token. Thereafter, we
        should call refresh_auth to fetch new tokens.
        """
        auth_endpoint = self._base_endpoint + "tokens"
        resp: Response = requests.post(url=auth_endpoint, json=self._credentials,
                                       timeout=self._general_timeout)
        assert (resp.status_code == 200)
        auth: Dict[str, str] = resp.json()
        self._access_token = auth["access_token"]
        self._refresh_token = auth["refresh_token"]
        logger.info("RADAR client initialized, auth token fetched")
        
    def refresh_auth(self) -> None:
        """Fetches new tokens upon expiry"""
        auth_refresh_url = self._base_endpoint + "/tokens/refresh"
        refresh_payload: Dict[str, str] = {
            "clientId": self._credentials["clientId"],
            "clientSecret": self._credentials["clientSecret"],
            "refreshToken": self._refresh_token
        }
        resp: Response = requests.post(url=auth_refresh_url, json=refresh_payload,
                                       timeout=self._general_timeout)
        assert(resp.status_code == 200)
        auth: Dict[str, str] = resp.json()
        self._access_token = auth["access_token"]
        self._refresh_token = auth["refresh_token"]

    def _auth_header(self, content_type: Optional[str] = None) -> Dict[str, str]:
        """Makes auth header to interact with RADAR endpoint"""
        auth: Dict[str, str] = {"Authorization": "Bearer " + self._access_token}
        if content_type:
            auth["Content-Type"] = content_type
        return auth

    def query_workspace_with(self, title: str, logger: logging.Logger) -> Tuple[bool, str]:
        wsp_url = self._base_endpoint + "workspaces"
        resp: Response = requests.get(url=wsp_url, headers=self._auth_header(),
                                      timeout=self._general_timeout)
        if resp.status_code in [401, 403]:
            logger.info("encountered auth issue, refreshing auth token")
            self.refresh_auth()
            resp = requests.get(url=wsp_url, headers=self._auth_header(),
                                          timeout=self._general_timeout)
        if resp.status_code == 200:
            logger.info(f"found workspace with title: {title}")
            for obj in resp.json()["data"]:
                if obj["descriptiveMetadata"]["title"] == title:
                    return True, obj["id"]
        logger.info(f"could not find workspace with title: {title}")
        return False, resp.text

    def create_dataset_with(self,
                            payload: Dict[str, Any],
                            logger: logging.Logger) -> Tuple[
                                    bool, Optional[str], Optional[str]]:
        dataset_url = self._base_endpoint + "workspaces/" + payload["parentId"] + "/datasets"
        resp: Response = requests.post(url=dataset_url, headers=self._auth_header(),
                                       json=payload, timeout=self._general_timeout)
        if resp.status_code in [401, 403]:
            logger.info("encountered auth issue, refreshing auth token")
            self.refresh_auth()
            resp = requests.post(url=dataset_url,
                                           headers=self._auth_header(),
                                           json=payload, timeout=self._general_timeout)
        if resp.status_code not in [200, 201]:
            logger.info(
                    f"could not create dataset: {payload['descriptiveMetadata']['title']}, response: {resp.json()}")
            return False, None, None
        logger.info(f"created dataset: {payload['descriptiveMetadata']['title']} with id: {resp.json()["id"]}")
        return True, resp.json()["id"], resp.json()["descriptiveMetadata"]["title"]

    def get_dataset_with(self, ds_id: str, logger: logging.Logger) -> Optional[str]:
        dataset_get_url = self._base_endpoint + "datasets/" + ds_id
        resp:Response = requests.get(url=dataset_get_url, headers=self._auth_header(),
                                     timeout=self._general_timeout)
        if resp.status_code in [401, 403]:
            logger.info("encountered auth issue, refreshing auth token")
            resp = requests.get(url=dataset_get_url, headers=self._auth_header(),
                                timeout=self._general_timeout)
        if resp.status_code == 200:
            return resp.json()
        else:
            logger.info(f"could not fetch dataset id: {ds_id}")
            return None

    def update_dataset_with(self, ds_id: str, newpayload: Dict[str, Any],
                            logger: logging.Logger) -> Tuple[bool, Optional[str], Optional[str]]:
        dataset_update_url = self._base_endpoint + "datasets/" + ds_id
        resp: Response = requests.put(url=dataset_update_url, headers=self._auth_header(),
                                       json=newpayload, timeout=self._general_timeout)
        if resp.status_code in [401, 403]:
            logger.info("encountered auth issue, refreshing auth token")
            self.refresh_auth()
            resp = requests.put(url=dataset_update_url, headers=self._auth_header(),
                                json=newpayload, timeout=self._general_timeout)
        if resp.status_code not in [200, 201]:
            logger.info(
                    f"could not update dataset(id: {ds_id} title: {newpayload['descriptiveMetadata']['title']})")
            return False, None, None
        logger.info(
                f"updated dataset(id: {ds_id} title: {newpayload['descriptiveMetadata']['title']})")
        return True, resp.json()["id"], resp.json()["descriptiveMetadata"]["title"]

    def start_review_dataset_with(self, ds_id: str,
                                  logger: logging.Logger) -> Tuple[bool, Optional[str]]:
        review_start_url = self._base_endpoint + "datasets/" + ds_id + "/startreview"
        resp: Response = requests.post(url=review_start_url, headers=self._auth_header(),
                                       timeout=self._general_timeout)
        if resp.status_code in [401, 403]:
            logger.info("encountered auth issue, refreshing auth token")
            self.refresh_auth()
            resp = requests.post(url=review_start_url, headers=self._auth_header(),
                                 timeout=self._general_timeout)
        if resp.status_code != 200:
            logger.info(f"could not set REVIEW status for dataset id: {ds_id}")
            return False, None
        ds_desc_url = self._base_endpoint + "datasets/" + ds_id
        resp = requests.get(url=ds_desc_url, headers=self._auth_header(),
                            timeout=self._general_timeout)
        if resp.status_code != 200:
            logger.info("could not fetch review token for dataset id: {ds_id}")
            return False, None
        return True, resp.json()["technicalMetadata"]["reviewToken"]

    def end_review_dataset_with(self, ds_id: str, logger: logging.Logger) -> bool:
        review_end_url = self._base_endpoint + "datasets/" + ds_id + "/endreview"
        resp: Response = requests.post(url=review_end_url,
                                       headers=self._auth_header(),
                                       timeout=self._general_timeout)
        if resp.status_code in [401, 403]:
            logger.info("encountered auth issue, refreshing auth token")
            self.refresh_auth()
            resp = requests.post(url=review_end_url,
                                 headers=self._auth_header(),
                                 timeout=self._general_timeout)
        if resp.status_code != 200:
            logger.info(f"could not unset REVIEW status for dataset id: {ds_id}")
        print(f"EndReview Status Code: {resp}")
        return resp.status_code == 200

    def publish_dataset_with(self, ds_id: str, logger: logging.Logger) -> bool:
        publish_url = self._base_endpoint + "datasets/" + ds_id + "/publish"
        resp: Response = requests.post(url=publish_url,
                                       headers=self._auth_header(),
                                       timeout=self._general_timeout)
        if resp.status_code in [401, 403]:
            logger.info("encountered auth issue, refreshing auth token")
            self.refresh_auth()
            resp = requests.post(url=publish_url,
                                 headers=self._auth_header(),
                                 timeout=self._general_timeout)
        if resp.status_code != 200:
            logger.info(f"could not publish dataset id: {ds_id}")
        print(f"Publish Response: {resp}")
        return resp.status_code == 200

    def check_if_dataset_published(self, ds_id: str, logger: logging.Logger) -> bool:
        dataset_get_url = self._base_endpoint + "datasets/" + ds_id
        resp: Response = requests.get(
            url=dataset_get_url, headers=self._auth_header(), timeout=self._general_timeout)
        if resp.status_code in [401, 403]:
            logger.info("encountered auth issue, refreshing auth token")
            self.refresh_auth()
            resp = requests.get(
                url=dataset_get_url, headers=self._auth_header(), timeout=self._general_timeout)
        if resp.status_code == 200:
            return resp.json()["state"] == "PUBLISHED"
        else:
            logger.info(f"could not fetch dataset id: {ds_id}")
            return False

    def check_dataset_dry_run(self, ds_id: str, logger: logging.Logger) -> bool:
        dataset_get_url = self._base_endpoint + "datasets/" + ds_id
        resp: Response = requests.get(
            url=dataset_get_url, headers=self._auth_header(), timeout=self._general_timeout)
        if resp.status_code in [401, 403]:
            logger.info("encountered auth issue, refreshing auth token")
            self.refresh_auth()
            resp = requests.get(
                url=dataset_get_url, headers=self._auth_header(), timeout=self._general_timeout)
        if resp.status_code == 200:
            return resp.json()["state"] == "REVIEW"
        else:
            logger.info(f"could not fetch dataset id: {ds_id}")
            return False

    def get_doi_for_dataset_with(self, ds_id: str, logger: logging.Logger) -> Optional[str]:
        doi_url = self._base_endpoint + "datasets/" + ds_id + "/doi"
        resp:Response = requests.get(url=doi_url,
                                     headers=self._auth_header(),
                                     timeout=self._general_timeout)
        if resp.status_code in [401, 403]:
            logger.info("encountered auth issue, refreshing auth token")
            resp = requests.get(url=doi_url,
                                headers=self._auth_header(),
                                timeout=self._general_timeout)
        if resp.status_code == 200:
            return resp.text
        else:
            logger.info(f"could not fetch DOI for dataset id: {ds_id}")
            return None

    def upload_files_from(self,
                         file_name: str,
                         file_path: str,
                         to: str,
                         logger: logging.Logger) -> Tuple[bool, str]:
        """
        Uploads provided file name with path for the dataset id specified by `to`.
        """
        file_url = self._upload_endpoint + to + "/file" 
        with open(file=file_path, mode="rb") as bf:
            mpe = MultipartEncoder(fields={
                "uploadedFile": (file_name, bf, "application/octet-stream")
            })
            resp: Response = requests.post(url=file_url,
                                            data=mpe,
                                            headers=self._auth_header(
                                                content_type=mpe.content_type))
            if resp.status_code in [401, 403]:
                logger.info("encountered auth issue, refreshing auth token")
                self.refresh_auth()
                resp = requests.post(url=file_url,
                                                data=mpe,
                                                headers=self._auth_header(
                                                    content_type=mpe.content_type))
            if resp.status_code not in [200, 201]:
                logger.info(f"could not upload {file_path} to dataset id: {to}")
                return False, resp.text
            return True, resp.text


def validate_public_review_url(url: str, timeout_sec: int = 60) -> bool:
    """Validates review links with simple http GET request"""
    resp: Response = requests.get(url=url, timeout=timeout_sec)
    return resp.status_code == 200
###############################################################################


if __name__ == "__main__":
    pass
